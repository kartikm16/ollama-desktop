from __future__ import annotations

import asyncio
from typing import Any

from agent.core.config import ModelConfig
from agent.core.messages import Message, ToolCall
from agent.core.tool_manager import ToolSpec
from agent.models.base import ModelProvider


class OllamaProvider(ModelProvider):
    def __init__(self, config: ModelConfig) -> None:
        self.config = config

    async def complete(self, messages: list[Message], tools: list[ToolSpec], stream: bool = True) -> Message:
        try:
            from ollama import AsyncClient
        except ImportError as exc:
            raise RuntimeError("Install the ollama package or choose another provider.") from exc

        client = AsyncClient(host=self.config.base_url)
        response = await client.chat(
            model=self.config.model,
            messages=[self._message_to_ollama(message) for message in messages],
            tools=[self._tool_to_ollama(tool) for tool in tools],
            stream=False,
            options={"temperature": self.config.temperature},
        )
        return self._message_from_ollama(response["message"])

    def _message_to_ollama(self, message: Message) -> dict[str, Any]:
        data: dict[str, Any] = {"role": message.role, "content": message.content}
        if message.tool_call_id:
            data["tool_call_id"] = message.tool_call_id
        if message.name:
            data["name"] = message.name
        if message.tool_calls:
            data["tool_calls"] = [
                {"function": {"name": call.name, "arguments": call.arguments}, "id": call.id}
                for call in message.tool_calls
            ]
        return data

    def _tool_to_ollama(self, tool: ToolSpec) -> dict[str, Any]:
        return {
            "type": "function",
            "function": {
                "name": tool.name,
                "description": tool.description,
                "parameters": tool.parameters_schema,
            },
        }

    def _message_from_ollama(self, raw: dict[str, Any]) -> Message:
        tool_calls = []
        for index, call in enumerate(raw.get("tool_calls") or []):
            function = call.get("function", {})
            tool_calls.append(
                ToolCall(
                    id=str(call.get("id") or f"call_{index}"),
                    name=function.get("name", ""),
                    arguments=function.get("arguments") or {},
                )
            )
        return Message(role="assistant", content=raw.get("content") or "", tool_calls=tool_calls)


class StaticProvider(ModelProvider):
    """Test helper that returns queued messages."""

    def __init__(self, responses: list[Message]) -> None:
        self.responses = responses

    async def complete(self, messages: list[Message], tools: list[ToolSpec], stream: bool = True) -> Message:
        await asyncio.sleep(0)
        if not self.responses:
            return Message(role="assistant", content="No queued response.")
        return self.responses.pop(0)
