from __future__ import annotations

from urllib.parse import quote_plus

from agent.core.tool_manager import PermissionLevel, Tool, ToolContext, ToolResult, ToolSpec
from agent.tools.common import text_schema


def web_search_tools() -> list[Tool]:
    return [
        Tool(
            spec=ToolSpec(
                name="web_search",
                description="Return a search URL for a query. Real search providers can replace this tool.",
                parameters_schema=text_schema({"query": {"type": "string"}}, ["query"]),
                permission=PermissionLevel.SAFE,
            ),
            handler=search,
        )
    ]


def search(args: dict, context: ToolContext) -> ToolResult:
    url = f"https://duckduckgo.com/?q={quote_plus(args['query'])}"
    return ToolResult(ok=True, content=f"Search URL: {url}", data={"url": url})
