from __future__ import annotations

import json
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field


PermissionMode = Literal["autonomous", "safe", "confirm", "never"]


class ModelConfig(BaseModel):
    provider: str = "ollama"
    model: str = "qwen3"
    temperature: float = 0.2
    api_key: str | None = None
    base_url: str | None = None


class ToolPolicy(BaseModel):
    default_permission: PermissionMode = "autonomous"
    require_confirmation: list[str] = Field(default_factory=lambda: ["filesystem_delete", "shell_execute"])
    disabled_tools: set[str] = Field(default_factory=set)
    shell_timeout_seconds: float = 30
    python_timeout_seconds: float = 30


class AgentConfig(BaseModel):
    model: ModelConfig = Field(default_factory=ModelConfig)
    workspace: Path = Field(default_factory=lambda: Path.cwd())
    max_iterations: int = 20
    tool_policy: ToolPolicy = Field(default_factory=ToolPolicy)
    memory_path: Path | None = Path(".agent_memory.json")
    stream: bool = True

    @classmethod
    def load(cls, path: str | Path | None = None) -> "AgentConfig":
        if path is None:
            return cls()
        config_path = Path(path)
        raw = config_path.read_text(encoding="utf-8")
        if config_path.suffix.lower() in {".yaml", ".yml"}:
            try:
                import yaml
            except ImportError as exc:
                raise RuntimeError("Install PyYAML to read YAML configuration files.") from exc
            data = yaml.safe_load(raw) or {}
        else:
            data = json.loads(raw)
        return cls.model_validate(data)
