from __future__ import annotations

import asyncio
import tempfile
from pathlib import Path

from agent.core.config import AgentConfig
from agent.core.tool_manager import PermissionLevel, Tool, ToolContext, ToolResult, ToolSpec
from agent.tools.common import text_schema


def python_tools(config: AgentConfig) -> list[Tool]:
    return [
        Tool(
            spec=ToolSpec(
                name="python_run",
                description="Run Python code in an isolated temporary script from the workspace.",
                parameters_schema=text_schema({"code": {"type": "string"}}, ["code"]),
                permission=PermissionLevel.CONFIRM,
                timeout_seconds=config.tool_policy.python_timeout_seconds,
            ),
            handler=run_python,
        )
    ]


async def run_python(args: dict, context: ToolContext) -> ToolResult:
    with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False, encoding="utf-8") as handle:
        handle.write(args["code"])
        script_path = Path(handle.name)
    try:
        process = await asyncio.create_subprocess_exec(
            "python",
            str(script_path),
            cwd=context.workspace,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, stderr = await process.communicate()
        content = (
            f"exit_code={process.returncode}\n"
            f"stdout:\n{stdout.decode(errors='replace')}\n"
            f"stderr:\n{stderr.decode(errors='replace')}"
        ).strip()
        return ToolResult(ok=process.returncode == 0, content=content, data={"exit_code": process.returncode})
    finally:
        script_path.unlink(missing_ok=True)
