from __future__ import annotations

from agent.core.config import AgentConfig
from agent.core.messages import ToolCall
from agent.core.tool_manager import ToolContext, ToolManager, ToolResult


class Executor:
    def __init__(self, tools: ToolManager, config: AgentConfig) -> None:
        self.tools = tools
        self.config = config

    async def run_tool(self, call: ToolCall) -> ToolResult:
        context = ToolContext(workspace=str(self.config.workspace), policy=self.config.tool_policy)
        try:
            return await self.tools.execute(call.name, call.arguments, context)
        except Exception as exc:
            return ToolResult(ok=False, content=f"{type(exc).__name__}: {exc}")
