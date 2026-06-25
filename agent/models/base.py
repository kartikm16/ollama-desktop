from __future__ import annotations

from abc import ABC, abstractmethod

from agent.core.messages import Message
from agent.core.tool_manager import ToolSpec


class ModelProvider(ABC):
    @abstractmethod
    async def complete(self, messages: list[Message], tools: list[ToolSpec], stream: bool = True) -> Message:
        raise NotImplementedError
