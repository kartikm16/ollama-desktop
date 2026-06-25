from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from agent.core.agent import Agent
from agent.core.config import AgentConfig
from agent.core.events import EventType
from agent.core.messages import Message, ToolCall
from agent.models.ollama import StaticProvider


class AgentLoopTests(unittest.IsolatedAsyncioTestCase):
    async def test_agent_runs_tool_and_finishes(self) -> None:
        provider = StaticProvider(
            [
                Message(
                    role="assistant",
                    content="",
                    tool_calls=[
                        ToolCall(id="1", name="web_search", arguments={"query": "autonomous agents"})
                    ],
                ),
                Message(role="assistant", content="Done."),
            ]
        )
        agent = Agent(config=AgentConfig(max_iterations=3, memory_path=None), provider=provider)

        events = [event async for event in agent.run("Research autonomous agents")]

        self.assertEqual(events[-1].type, EventType.COMPLETE)
        self.assertEqual(events[-1].message, "Done.")
        self.assertTrue(any(event.type == EventType.TOOL_FINISHED for event in events))

    async def test_agent_persists_memory_to_disk(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            memory_path = Path(tmp) / "memory.json"
            first = Agent(
                config=AgentConfig(max_iterations=1, memory_path=memory_path),
                provider=StaticProvider([Message(role="assistant", content="Remembered.")]),
            )

            events = [event async for event in first.run("remember my favorite color is blue")]
            second = Agent(
                config=AgentConfig(max_iterations=1, memory_path=memory_path),
                provider=StaticProvider([Message(role="assistant", content="Loaded.")]),
            )

            self.assertEqual(events[-1].type, EventType.COMPLETE)
            self.assertTrue(memory_path.exists())
            self.assertTrue(
                any("favorite color is blue" in message.content for message in second.memory.conversation.messages)
            )
