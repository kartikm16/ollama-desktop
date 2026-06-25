from __future__ import annotations

from agent.core.config import AgentConfig
from agent.core.tool_manager import ToolManager
from agent.tools.browser import browser_tools
from agent.tools.filesystem import filesystem_tools
from agent.tools.git import git_tools
from agent.tools.media import media_tools
from agent.tools.python import python_tools
from agent.tools.shell import shell_tools
from agent.tools.web_search import web_search_tools


def register_builtin_tools(manager: ToolManager, config: AgentConfig) -> None:
    for tool in [
        *filesystem_tools(),
        *shell_tools(config),
        *python_tools(config),
        *browser_tools(),
        *web_search_tools(),
        *git_tools(),
        *media_tools(),
    ]:
        manager.register(tool)
