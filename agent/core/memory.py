from __future__ import annotations

import hashlib
from pathlib import Path

from pydantic import BaseModel, Field

from agent.core.messages import Message


class ObservationCache(BaseModel):
    entries: dict[str, str] = Field(default_factory=dict)

    def get(self, key: str) -> str | None:
        return self.entries.get(key)

    def set(self, key: str, value: str) -> None:
        self.entries[key] = value


class ConversationMemory(BaseModel):
    messages: list[Message] = Field(default_factory=list)

    def add(self, message: Message) -> None:
        self.messages.append(message)

    def compact(self, max_messages: int = 40) -> None:
        if len(self.messages) <= max_messages:
            return
        kept = self.messages[-max_messages:]
        summary = Message(
            role="system",
            content=f"Earlier conversation compressed. {len(self.messages) - len(kept)} messages omitted.",
        )
        self.messages = [summary, *kept]


class WorkspaceMemory(BaseModel):
    file_summaries: dict[str, str] = Field(default_factory=dict)
    file_hashes: dict[str, str] = Field(default_factory=dict)

    def remember_file(self, path: Path, content: str) -> None:
        digest = hashlib.sha256(content.encode("utf-8", errors="ignore")).hexdigest()
        key = str(path)
        if self.file_hashes.get(key) == digest:
            return
        self.file_hashes[key] = digest
        self.file_summaries[key] = self._summarize(content)

    def _summarize(self, content: str, limit: int = 1200) -> str:
        clean = " ".join(content.split())
        return clean[:limit] + ("..." if len(clean) > limit else "")


class AgentMemory(BaseModel):
    conversation: ConversationMemory = Field(default_factory=ConversationMemory)
    observations: ObservationCache = Field(default_factory=ObservationCache)
    workspace: WorkspaceMemory = Field(default_factory=WorkspaceMemory)

    @classmethod
    def load(cls, path: Path) -> "AgentMemory":
        if not path.exists():
            return cls()
        return cls.model_validate_json(path.read_text(encoding="utf-8"))

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(self.model_dump_json(indent=2), encoding="utf-8")
