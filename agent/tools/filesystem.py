from __future__ import annotations

import shutil
from pathlib import Path

from agent.core.tool_manager import PermissionLevel, Tool, ToolContext, ToolResult, ToolSpec
from agent.tools.common import text_schema, workspace_path


def filesystem_tools() -> list[Tool]:
    return [
        Tool(
            spec=ToolSpec(
                name="filesystem_read",
                description="Read a UTF-8 text file from the workspace.",
                parameters_schema=text_schema(
                    {"path": {"type": "string", "description": "File path, absolute or workspace-relative."}},
                    ["path"],
                ),
            ),
            handler=read_file,
        ),
        Tool(
            spec=ToolSpec(
                name="filesystem_write",
                description="Write UTF-8 text to a file, creating parent directories.",
                parameters_schema=text_schema(
                    {
                        "path": {"type": "string"},
                        "content": {"type": "string"},
                        "overwrite": {"type": "boolean", "default": False},
                    },
                    ["path", "content"],
                ),
                permission=PermissionLevel.CONFIRM,
            ),
            handler=write_file,
        ),
        Tool(
            spec=ToolSpec(
                name="filesystem_edit",
                description="Replace text within a UTF-8 file.",
                parameters_schema=text_schema(
                    {
                        "path": {"type": "string"},
                        "old": {"type": "string"},
                        "new": {"type": "string"},
                    },
                    ["path", "old", "new"],
                ),
                permission=PermissionLevel.CONFIRM,
            ),
            handler=edit_file,
        ),
        Tool(
            spec=ToolSpec(
                name="filesystem_move",
                description="Move or rename a file or directory.",
                parameters_schema=text_schema({"source": {"type": "string"}, "destination": {"type": "string"}}, ["source", "destination"]),
                permission=PermissionLevel.CONFIRM,
            ),
            handler=move_path,
        ),
        Tool(
            spec=ToolSpec(
                name="filesystem_delete",
                description="Delete a file or empty directory.",
                parameters_schema=text_schema({"path": {"type": "string"}}, ["path"]),
                permission=PermissionLevel.CONFIRM,
            ),
            handler=delete_path,
        ),
        Tool(
            spec=ToolSpec(
                name="filesystem_search",
                description="Search text files by glob and substring.",
                parameters_schema=text_schema(
                    {
                        "query": {"type": "string"},
                        "glob": {"type": "string", "default": "**/*"},
                        "max_results": {"type": "integer", "default": 50},
                    },
                    ["query"],
                ),
            ),
            handler=search_files,
        ),
    ]


def read_file(args: dict, context: ToolContext) -> ToolResult:
    path = workspace_path(context.workspace, args["path"])
    return ToolResult(ok=True, content=path.read_text(encoding="utf-8"))


def write_file(args: dict, context: ToolContext) -> ToolResult:
    path = workspace_path(context.workspace, args["path"])
    if path.exists() and not args.get("overwrite", False):
        return ToolResult(ok=False, content=f"{path} already exists. Pass overwrite=true to replace it.")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(args["content"], encoding="utf-8")
    return ToolResult(ok=True, content=f"Wrote {path}", data={"path": str(path)})


def edit_file(args: dict, context: ToolContext) -> ToolResult:
    path = workspace_path(context.workspace, args["path"])
    content = path.read_text(encoding="utf-8")
    if args["old"] not in content:
        return ToolResult(ok=False, content="Text to replace was not found.")
    updated = content.replace(args["old"], args["new"], 1)
    path.write_text(updated, encoding="utf-8")
    return ToolResult(ok=True, content=f"Edited {path}", data={"path": str(path)})


def move_path(args: dict, context: ToolContext) -> ToolResult:
    source = workspace_path(context.workspace, args["source"])
    destination = workspace_path(context.workspace, args["destination"])
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(source), str(destination))
    return ToolResult(ok=True, content=f"Moved {source} to {destination}")


def delete_path(args: dict, context: ToolContext) -> ToolResult:
    path = workspace_path(context.workspace, args["path"])
    if path.is_dir():
        path.rmdir()
    else:
        path.unlink()
    return ToolResult(ok=True, content=f"Deleted {path}")


def search_files(args: dict, context: ToolContext) -> ToolResult:
    root = Path(context.workspace)
    query = args["query"]
    pattern = args.get("glob") or "**/*"
    max_results = int(args.get("max_results") or 50)
    matches: list[str] = []
    for path in root.glob(pattern):
        if not path.is_file() or len(matches) >= max_results:
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        if query in text:
            rel = path.relative_to(root)
            line_no = next((i for i, line in enumerate(text.splitlines(), 1) if query in line), 1)
            matches.append(f"{rel}:{line_no}")
    return ToolResult(ok=True, content="\n".join(matches) or "No matches found.", data={"count": len(matches)})
