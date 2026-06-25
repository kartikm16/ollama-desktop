from __future__ import annotations

import asyncio
import webbrowser
from urllib.parse import urlparse

from agent.core.tool_manager import PermissionLevel, Tool, ToolContext, ToolResult, ToolSpec
from agent.tools.common import text_schema


def browser_tools() -> list[Tool]:
    return [
        Tool(
            spec=ToolSpec(
                name="browser_open",
                description="Open a URL in the user's default desktop browser.",
                parameters_schema=text_schema({"url": {"type": "string"}}, ["url"]),
                permission=PermissionLevel.CONFIRM,
            ),
            handler=open_page,
        )
    ]


async def open_page(args: dict, context: ToolContext) -> ToolResult:
    url = normalize_url(args["url"])
    opened = await asyncio.to_thread(webbrowser.open, url, 2, True)
    if not opened:
        return ToolResult(ok=False, content=f"Could not open {url} in the default browser.")
    return ToolResult(ok=True, content=f"Opened {url} in the default browser.", data={"url": url})


def normalize_url(url: str) -> str:
    parsed = urlparse(url)
    if parsed.scheme:
        return url
    return f"https://{url}"
