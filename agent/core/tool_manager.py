from __future__ import annotations

import asyncio
from enum import Enum
from typing import Any, Callable, Awaitable

from pydantic import BaseModel, Field

from agent.core.config import ToolPolicy


class PermissionLevel(str, Enum):
    SAFE = "safe"
    CONFIRM = "confirm"
    NEVER = "never"


class ToolContext(BaseModel):
    workspace: str
    policy: ToolPolicy


class ToolResult(BaseModel):
    ok: bool
    content: str
    data: dict[str, Any] = Field(default_factory=dict)


class ToolSpec(BaseModel):
    name: str
    description: str
    parameters_schema: dict[str, Any]
    permission: PermissionLevel = PermissionLevel.SAFE
    timeout_seconds: float = 30


ToolHandler = Callable[[dict[str, Any], ToolContext], Awaitable[ToolResult] | ToolResult]


class Tool(BaseModel):
    spec: ToolSpec
    handler: ToolHandler = Field(exclude=True)

    model_config = {"arbitrary_types_allowed": True}

    async def execute(self, arguments: dict[str, Any], context: ToolContext) -> ToolResult:
        self._validate(arguments)
        result = self.handler(arguments, context)
        if asyncio.iscoroutine(result):
            return await asyncio.wait_for(result, timeout=self.spec.timeout_seconds)
        return result

    def _validate(self, arguments: dict[str, Any]) -> None:
        required = self.spec.parameters_schema.get("required", [])
        missing = [name for name in required if name not in arguments]
        if missing:
            raise ValueError(f"Missing required argument(s): {', '.join(missing)}")


class ToolManager:
    def __init__(self, policy: ToolPolicy | None = None) -> None:
        self.policy = policy or ToolPolicy()
        self._tools: dict[str, Tool] = {}

    def register(self, tool: Tool) -> None:
        if tool.spec.name in self.policy.disabled_tools:
            return
        self._tools[tool.spec.name] = tool

    def discover(self) -> list[ToolSpec]:
        return [tool.spec for tool in self._tools.values()]

    def get(self, name: str) -> Tool:
        try:
            return self._tools[name]
        except KeyError as exc:
            raise KeyError(f"Unknown tool: {name}") from exc

    async def execute(self, name: str, arguments: dict[str, Any], context: ToolContext) -> ToolResult:
        tool = self.get(name)
        if tool.spec.permission == PermissionLevel.NEVER:
            return ToolResult(ok=False, content=f"Tool {name} is disabled by policy.")
        return await tool.execute(arguments, context)
