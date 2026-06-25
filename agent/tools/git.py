from __future__ import annotations

from agent.core.tool_manager import PermissionLevel, Tool, ToolContext, ToolResult, ToolSpec
from agent.tools.common import text_schema
from agent.tools.shell import execute_shell


def git_tools() -> list[Tool]:
    return [
        Tool(
            spec=ToolSpec(
                name="git_status",
                description="Return short git status for the workspace.",
                parameters_schema=text_schema({}, []),
            ),
            handler=lambda args, context: execute_shell({"command": "git status --short"}, context),
        ),
        Tool(
            spec=ToolSpec(
                name="git_run",
                description="Run a git command in the workspace.",
                parameters_schema=text_schema({"args": {"type": "string", "description": "Arguments after git."}}, ["args"]),
                permission=PermissionLevel.CONFIRM,
            ),
            handler=lambda args, context: execute_shell({"command": f"git {args['args']}"}, context),
        ),
    ]
