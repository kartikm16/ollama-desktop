from __future__ import annotations

from pathlib import Path


def workspace_path(workspace: str, value: str) -> Path:
    path = Path(value)
    if not path.is_absolute():
        path = Path(workspace) / path
    return path.resolve()


def text_schema(properties: dict, required: list[str]) -> dict:
    return {"type": "object", "properties": properties, "required": required}
