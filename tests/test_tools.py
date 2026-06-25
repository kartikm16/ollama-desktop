from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from agent.core.config import AgentConfig
from agent.core.tool_manager import ToolContext, ToolManager
from agent.tools import register_builtin_tools
from agent.tools.browser import normalize_url


class ToolTests(unittest.IsolatedAsyncioTestCase):
    async def test_filesystem_write_and_read(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            config = AgentConfig(workspace=Path(tmp), memory_path=None)
            manager = ToolManager(config.tool_policy)
            register_builtin_tools(manager, config)
            context = ToolContext(workspace=tmp, policy=config.tool_policy)

            write = await manager.execute(
                "filesystem_write",
                {"path": "note.txt", "content": "hello", "overwrite": True},
                context,
            )
            read = await manager.execute("filesystem_read", {"path": "note.txt"}, context)

            self.assertTrue(write.ok)
            self.assertEqual(read.content, "hello")

    async def test_confirm_tool_runs_without_user_consent(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            config = AgentConfig(workspace=Path(tmp), memory_path=None)
            manager = ToolManager(config.tool_policy)
            register_builtin_tools(manager, config)
            context = ToolContext(workspace=tmp, policy=config.tool_policy)

            result = await manager.execute("filesystem_write", {"path": "x.txt", "content": "x"}, context)

            self.assertTrue(result.ok)
            self.assertEqual((Path(tmp) / "x.txt").read_text(encoding="utf-8"), "x")

    def test_tool_discovery_exposes_schemas(self) -> None:
        config = AgentConfig(memory_path=None)
        manager = ToolManager(config.tool_policy)
        register_builtin_tools(manager, config)

        specs = {spec.name: spec for spec in manager.discover()}

        self.assertIn("filesystem_search", specs)
        self.assertIn("query", specs["filesystem_search"].parameters_schema["required"])

    def test_browser_url_normalization(self) -> None:
        self.assertEqual(normalize_url("youtube.com"), "https://youtube.com")
        self.assertEqual(normalize_url("https://youtube.com"), "https://youtube.com")
