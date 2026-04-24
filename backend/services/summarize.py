"""Claude-based meeting summarization with structured output via tool use.

We define a ``save_notes`` tool with a typed JSON-schema ``input_schema``; the
model calls the tool rather than emitting free-form JSON, so the output is
always valid and typed.
"""

from __future__ import annotations

import os
from typing import Any, Protocol

from anthropic import Anthropic

from schemas import ActionItem, MeetingSummary


SAVE_NOTES_TOOL: dict[str, Any] = {
    "name": "save_notes",
    "description": "Record structured meeting notes extracted from a transcript.",
    "input_schema": {
        "type": "object",
        "properties": {
            "summary": {
                "type": "string",
                "description": "A one-paragraph summary of the meeting (2-4 sentences).",
            },
            "topics": {
                "type": "array",
                "description": "The main topics discussed, each a short phrase.",
                "items": {"type": "string"},
            },
            "action_items": {
                "type": "array",
                "description": "Concrete to-dos that came out of the meeting.",
                "items": {
                    "type": "object",
                    "properties": {
                        "description": {"type": "string"},
                        "assignee": {"type": ["string", "null"]},
                        "due": {"type": ["string", "null"]},
                    },
                    "required": ["description"],
                },
            },
            "decisions": {
                "type": "array",
                "description": "Decisions made during the meeting.",
                "items": {"type": "string"},
            },
        },
        "required": ["summary", "topics", "action_items", "decisions"],
    },
}


SYSTEM_PROMPT = """You extract structured notes from meeting transcripts.

You MUST call the save_notes tool exactly once with your extracted notes. Do \
not respond in prose. If the transcript is too short or unintelligible, still \
call save_notes — use empty arrays and a short summary explaining the gap."""


class Summarizer(Protocol):
    def summarize(self, transcript: str) -> MeetingSummary: ...


class ClaudeSummarizer:
    def __init__(self, client: Anthropic | None = None, model: str | None = None) -> None:
        self.client = client or Anthropic(api_key=os.environ.get("ANTHROPIC_API_KEY"))
        self.model = model or os.environ.get("CLAUDE_MODEL", "claude-sonnet-4-6")

    def summarize(self, transcript: str) -> MeetingSummary:
        response = self.client.messages.create(
            model=self.model,
            max_tokens=2048,
            system=SYSTEM_PROMPT,
            tools=[SAVE_NOTES_TOOL],
            tool_choice={"type": "tool", "name": "save_notes"},
            messages=[{"role": "user", "content": f"Transcript:\n\n{transcript}"}],
        )
        for block in response.content:
            if block.type == "tool_use" and block.name == "save_notes":
                args = block.input or {}
                return MeetingSummary(
                    summary=args.get("summary", ""),
                    topics=list(args.get("topics", [])),
                    action_items=[ActionItem(**a) for a in args.get("action_items", [])],
                    decisions=list(args.get("decisions", [])),
                )
        raise RuntimeError("Model did not call save_notes tool")
