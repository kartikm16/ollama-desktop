from __future__ import annotations

import json
from typing import Any

from agent.core.config import ModelConfig
from agent.core.messages import Message, ToolCall
from agent.core.tool_manager import ToolSpec
from agent.models.base import ModelProvider


class OpenAICompatibleProvider(ModelProvider):
    def __init__(self, config: ModelConfig) -> None:
        self.config = config

    async def complete(self, messages: list[Message], tools: list[ToolSpec], stream: bool = True) -> Message:
        try:
            from openai import AsyncOpenAI
        except ImportError as exc:
            raise RuntimeError("Install the openai package for OpenAI/OpenRouter providers.") from exc

        client = AsyncOpenAI(api_key=self.config.api_key, base_url=self.config.base_url)
        response = await client.chat.completions.create(
            model=self.config.model,
            messages=[self._message_to_openai(message) for message in messages],
            tools=[self._tool_to_openai(tool) for tool in tools],
            temperature=self.config.temperature,
        )
        choice = response.choices[0].message
        calls = []
        for call in choice.tool_calls or []:
            args = call.function.arguments or "{}"
            try:
                parsed_args = json.loads(args)
            except Exception:
                parsed_args = {"raw": args}
            calls.append(ToolCall(id=call.id, name=call.function.name, arguments=parsed_args))
        return Message(role="assistant", content=choice.content or "", tool_calls=calls)

    def _message_to_openai(self, message: Message) -> dict[str, Any]:
        data: dict[str, Any] = {"role": message.role, "content": message.content}
        if message.tool_call_id:
            data["tool_call_id"] = message.tool_call_id
        if message.name:
            data["name"] = message.name
        if message.tool_calls:
            data["tool_calls"] = [
                {
                    "id": call.id,
                    "type": "function",
                    "function": {"name": call.name, "arguments": json.dumps(call.arguments)},
                }
                for call in message.tool_calls
            ]
        return data

    def _tool_to_openai(self, tool: ToolSpec) -> dict[str, Any]:
        return {
            "type": "function",
            "function": {
                "name": tool.name,
                "description": tool.description,
                "parameters": tool.parameters_schema,
            },
        }
