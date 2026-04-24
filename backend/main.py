import json
import os
import uuid
from contextlib import asynccontextmanager
from pathlib import Path

from dotenv import load_dotenv
from fastapi import (
    BackgroundTasks,
    Depends,
    FastAPI,
    File,
    Form,
    HTTPException,
    UploadFile,
)
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from db import SessionLocal, get_session, init_db
from models import Meeting, MeetingStatus
from schemas import ActionItem, MeetingListItem, MeetingOut
from services.summarize import ClaudeSummarizer, Summarizer
from services.transcribe import Transcriber, WhisperTranscriber


load_dotenv()

UPLOAD_DIR = Path(os.environ.get("UPLOAD_DIR", "./uploads"))
CORS_ORIGIN = os.environ.get("CORS_ORIGIN", "http://localhost:3000")


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    yield


app = FastAPI(title="Meeting Notes SaaS", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[CORS_ORIGIN],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Services are module-level so tests can monkey-patch them cleanly.
transcriber: Transcriber = WhisperTranscriber()
summarizer: Summarizer | None = None


def get_summarizer() -> Summarizer:
    """Lazily built so the server starts even without ANTHROPIC_API_KEY
    (uploads will fail at summarize time, not at boot)."""
    global summarizer
    if summarizer is None:
        summarizer = ClaudeSummarizer()
    return summarizer


def process_meeting(meeting_id: int) -> None:
    """Background job: transcribe → summarize → persist. Runs in a threadpool."""
    db: Session = SessionLocal()
    try:
        meeting = db.get(Meeting, meeting_id)
        if meeting is None:
            return

        try:
            meeting.status = MeetingStatus.TRANSCRIBING.value
            db.commit()
            transcript = transcriber.transcribe(meeting.file_path)

            meeting.transcript = transcript
            meeting.status = MeetingStatus.SUMMARIZING.value
            db.commit()

            notes = get_summarizer().summarize(transcript)
            meeting.summary = notes.summary
            meeting.topics_json = json.dumps(notes.topics)
            meeting.action_items_json = json.dumps([a.model_dump() for a in notes.action_items])
            meeting.decisions_json = json.dumps(notes.decisions)
            meeting.status = MeetingStatus.READY.value
            db.commit()
        except Exception as exc:  # noqa: BLE001
            meeting.status = MeetingStatus.FAILED.value
            meeting.error = f"{type(exc).__name__}: {exc}"
            db.commit()
    finally:
        db.close()


def to_out(m: Meeting) -> MeetingOut:
    return MeetingOut(
        id=m.id,
        title=m.title,
        filename=m.filename,
        status=m.status,
        error=m.error,
        transcript=m.transcript,
        summary=m.summary,
        topics=json.loads(m.topics_json) if m.topics_json else [],
        action_items=[ActionItem(**a) for a in json.loads(m.action_items_json or "[]")],
        decisions=json.loads(m.decisions_json) if m.decisions_json else [],
        created_at=m.created_at,
        updated_at=m.updated_at,
    )


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/meetings", response_model=MeetingOut, status_code=201)
async def create_meeting(
    background: BackgroundTasks,
    title: str = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_session),
) -> MeetingOut:
    if not file.filename:
        raise HTTPException(400, "File must have a name")

    suffix = Path(file.filename).suffix
    stored_name = f"{uuid.uuid4().hex}{suffix}"
    dest = UPLOAD_DIR / stored_name
    dest.write_bytes(await file.read())

    meeting = Meeting(
        title=title.strip() or file.filename,
        filename=file.filename,
        file_path=str(dest),
        status=MeetingStatus.PENDING.value,
    )
    db.add(meeting)
    db.commit()
    db.refresh(meeting)

    background.add_task(process_meeting, meeting.id)
    return to_out(meeting)


@app.get("/meetings", response_model=list[MeetingListItem])
def list_meetings(db: Session = Depends(get_session)) -> list[MeetingListItem]:
    rows = db.query(Meeting).order_by(Meeting.created_at.desc()).all()
    return [MeetingListItem.model_validate(r) for r in rows]


@app.get("/meetings/{meeting_id}", response_model=MeetingOut)
def get_meeting(meeting_id: int, db: Session = Depends(get_session)) -> MeetingOut:
    meeting = db.get(Meeting, meeting_id)
    if meeting is None:
        raise HTTPException(404, "Meeting not found")
    return to_out(meeting)


@app.delete("/meetings/{meeting_id}", status_code=204)
def delete_meeting(meeting_id: int, db: Session = Depends(get_session)) -> None:
    meeting = db.get(Meeting, meeting_id)
    if meeting is None:
        raise HTTPException(404, "Meeting not found")
    try:
        Path(meeting.file_path).unlink(missing_ok=True)
    except OSError:
        pass  # file cleanup is best-effort
    db.delete(meeting)
    db.commit()
