from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ActionItem(BaseModel):
    description: str
    assignee: str | None = None
    due: str | None = None


class MeetingSummary(BaseModel):
    """Structured notes extracted by Claude."""

    summary: str
    topics: list[str]
    action_items: list[ActionItem]
    decisions: list[str]


class MeetingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    filename: str
    status: str
    error: str | None = None
    transcript: str | None = None
    summary: str | None = None
    topics: list[str] = []
    action_items: list[ActionItem] = []
    decisions: list[str] = []
    created_at: datetime
    updated_at: datetime


class MeetingListItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    status: str
    created_at: datetime
