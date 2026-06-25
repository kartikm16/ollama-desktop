from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class EventType(str, Enum):
    PLAN_CREATED = "plan_created"
    PLAN_UPDATED = "plan_updated"
    MODEL_MESSAGE = "model_message"
    TOOL_STARTED = "tool_started"
    TOOL_FINISHED = "tool_finished"
    TOOL_FAILED = "tool_failed"
    REFLECTION = "reflection"
    COMPLETE = "complete"


class Event(BaseModel):
    type: EventType
    message: str
    payload: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=datetime.utcnow)
