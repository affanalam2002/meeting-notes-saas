import io
import shutil
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import main
from db import SessionLocal, engine, init_db
from models import Meeting, MeetingStatus
from schemas import ActionItem, MeetingSummary


class FakeTranscriber:
    def __init__(self, output: str = "hello everyone this is a test meeting") -> None:
        self.output = output
        self.calls: list[str] = []

    def transcribe(self, file_path: str) -> str:
        self.calls.append(file_path)
        return self.output


class FailingTranscriber:
    def transcribe(self, file_path: str) -> str:
        raise RuntimeError("whisper exploded")


class FakeSummarizer:
    def summarize(self, transcript: str) -> MeetingSummary:
        return MeetingSummary(
            summary=f"Meeting about: {transcript[:20]}",
            topics=["t1", "t2"],
            action_items=[ActionItem(description="do X", assignee="Alice")],
            decisions=["use Postgres"],
        )


@pytest.fixture(autouse=True)
def clean_state(tmp_path, monkeypatch):
    # Wipe DB rows and uploads between tests; reset module-level services.
    init_db()
    with SessionLocal() as db:
        db.query(Meeting).delete()
        db.commit()

    upload_dir = tmp_path / "uploads"
    upload_dir.mkdir()
    monkeypatch.setattr(main, "UPLOAD_DIR", upload_dir)

    # Default services; individual tests can override.
    fake = FakeTranscriber()
    monkeypatch.setattr(main, "transcriber", fake)
    monkeypatch.setattr(main, "summarizer", FakeSummarizer())
    yield

    engine.dispose()
    shutil.rmtree("uploads_test", ignore_errors=True)
    Path("./data/test_meetings.db").unlink(missing_ok=True)


@pytest.fixture
def client():
    return TestClient(main.app)


def _audio_file() -> tuple[str, io.BytesIO, str]:
    return ("meeting.mp3", io.BytesIO(b"fake audio bytes"), "audio/mpeg")


def test_create_meeting_enqueues_processing(client):
    resp = client.post(
        "/meetings",
        data={"title": "Q3 Planning"},
        files={"file": _audio_file()},
    )
    assert resp.status_code == 201, resp.text
    data = resp.json()
    assert data["title"] == "Q3 Planning"
    # TestClient runs background tasks inline after the response, so by now
    # the meeting should be processed through to READY.
    get_resp = client.get(f"/meetings/{data['id']}")
    assert get_resp.status_code == 200
    meeting = get_resp.json()
    assert meeting["status"] == MeetingStatus.READY.value
    assert meeting["transcript"].startswith("hello everyone")
    assert meeting["summary"].startswith("Meeting about:")
    assert meeting["topics"] == ["t1", "t2"]
    assert meeting["action_items"][0]["assignee"] == "Alice"
    assert meeting["decisions"] == ["use Postgres"]


def test_list_meetings_returns_items_newest_first(client):
    client.post("/meetings", data={"title": "First"}, files={"file": _audio_file()})
    client.post("/meetings", data={"title": "Second"}, files={"file": _audio_file()})
    resp = client.get("/meetings")
    assert resp.status_code == 200
    items = resp.json()
    assert [m["title"] for m in items] == ["Second", "First"]


def test_get_missing_meeting_404(client):
    resp = client.get("/meetings/99999")
    assert resp.status_code == 404


def test_delete_meeting_removes_row_and_file(client, tmp_path, monkeypatch):
    monkeypatch.setattr(main, "UPLOAD_DIR", tmp_path)
    resp = client.post("/meetings", data={"title": "To delete"}, files={"file": _audio_file()})
    meeting_id = resp.json()["id"]
    with SessionLocal() as db:
        path = db.get(Meeting, meeting_id).file_path
    assert Path(path).exists()

    del_resp = client.delete(f"/meetings/{meeting_id}")
    assert del_resp.status_code == 204
    assert client.get(f"/meetings/{meeting_id}").status_code == 404
    assert not Path(path).exists()


def test_transcription_failure_sets_failed_status(client, monkeypatch):
    monkeypatch.setattr(main, "transcriber", FailingTranscriber())
    resp = client.post("/meetings", data={"title": "Bad"}, files={"file": _audio_file()})
    meeting_id = resp.json()["id"]
    get_resp = client.get(f"/meetings/{meeting_id}")
    data = get_resp.json()
    assert data["status"] == MeetingStatus.FAILED.value
    assert "whisper exploded" in data["error"]
    assert data["summary"] is None


def test_title_defaults_to_filename_when_blank(client):
    resp = client.post("/meetings", data={"title": "   "}, files={"file": _audio_file()})
    assert resp.status_code == 201
    assert resp.json()["title"] == "meeting.mp3"
