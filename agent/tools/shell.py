from __future__ import annotations

import asyncio

from agent.core.config import AgentConfig
from agent.core.tool_manager import PermissionLevel, Tool, ToolContext, ToolResult, ToolSpec
from agent.tools.common import text_schema


def shell_tools(config: AgentConfig) -> list[Tool]:
    return [
        Tool(
            spec=ToolSpec(
                name="shell_execute",
                description="Execute a shell command in the workspace and capture stdout, stderr, and exit code.",
                parameters_schema=text_schema({"command": {"type": "string"}}, ["command"]),
                permission=PermissionLevel.CONFIRM,
                timeout_seconds=config.tool_policy.shell_timeout_seconds,
            ),
            handler=execute_shell,
        )
    ]


async def execute_shell(args: dict, context: ToolContext) -> ToolResult:
    command = args["command"]
    process = await asyncio.create_subprocess_shell(
        command,
        cwd=context.workspace,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    stdout, stderr = await process.communicate()
    out = stdout.decode(errors="replace")
    err = stderr.decode(errors="replace")
    content = f"exit_code={process.returncode}\nstdout:\n{out}\nstderr:\n{err}".strip()
    return ToolResult(ok=process.returncode == 0, content=content, data={"exit_code": process.returncode})
