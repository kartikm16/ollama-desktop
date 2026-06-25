from __future__ import annotations

from collections.abc import AsyncIterator
from pathlib import Path

from agent.core.config import AgentConfig
from agent.core.events import Event, EventType
from agent.core.executor import Executor
from agent.core.memory import AgentMemory
from agent.core.messages import Message
from agent.core.planner import Planner
from agent.core.prompts import SYSTEM_PROMPT
from agent.core.reasoning import SelfCritic
from agent.core.tool_manager import ToolManager
from agent.models.base import ModelProvider
from agent.models.factory import create_provider
from agent.tools import register_builtin_tools


class Agent:
    def __init__(
        self,
        config: AgentConfig | None = None,
        provider: ModelProvider | None = None,
        tools: ToolManager | None = None,
        memory: AgentMemory | None = None,
    ) -> None:
        self.config = config or AgentConfig()
        self.config.workspace = self.config.workspace.resolve()
        self.config.memory_path = self._resolve_memory_path(self.config.memory_path)
        self.memory = memory or self._load_memory()
        self.planner = Planner()
        self.critic = SelfCritic()
        self.tools = tools or ToolManager(self.config.tool_policy)
        register_builtin_tools(self.tools, self.config)
        self.provider = provider or create_provider(self.config.model)
        self.executor = Executor(self.tools, self.config)

    def _resolve_memory_path(self, path: Path | None) -> Path | None:
        if path is None:
            return None
        memory_path = path
        if not memory_path.is_absolute():
            memory_path = self.config.workspace / memory_path
        return memory_path.resolve()

    def _load_memory(self) -> AgentMemory:
        if self.config.memory_path is None:
            return AgentMemory()
        return AgentMemory.load(self.config.memory_path)

    def _save_memory(self) -> None:
        if self.config.memory_path is not None:
            self.memory.save(self.config.memory_path)

    async def run(self, prompt: str) -> AsyncIterator[Event]:
        plan = self.planner.create_plan(prompt)
        yield Event(type=EventType.PLAN_CREATED, message="Created execution plan.", payload=plan.model_dump())

        messages = [Message(role="system", content=SYSTEM_PROMPT), *self.memory.conversation.messages]
        messages.append(Message(role="user", content=prompt))
        self.memory.conversation.add(Message(role="user", content=prompt))
        self._save_memory()

        latest_observation: str | None = None
        for iteration in range(1, self.config.max_iterations + 1):
            response = await self.provider.complete(messages, self.tools.discover(), stream=self.config.stream)
            messages.append(response)
            self.memory.conversation.add(response)
            self._save_memory()
            yield Event(type=EventType.MODEL_MESSAGE, message=response.content, payload={"iteration": iteration})

            if not response.tool_calls:
                reflection = self.critic.reflect(messages, latest_observation)
                plan = self.planner.mark_progress(plan, "final")
                yield Event(type=EventType.REFLECTION, message=reflection.progress, payload=reflection.model_dump())
                yield Event(type=EventType.COMPLETE, message=response.content, payload=plan.model_dump())
                return

            for call in response.tool_calls:
                yield Event(type=EventType.TOOL_STARTED, message=f"Running {call.name}", payload=call.model_dump())
                result = await self.executor.run_tool(call)
                latest_observation = result.content
                event_type = EventType.TOOL_FINISHED if result.ok else EventType.TOOL_FAILED
                yield Event(type=event_type, message=result.content, payload={"tool": call.name, "ok": result.ok, **result.data})
                tool_message = Message(
                    role="tool",
                    name=call.name,
                    tool_call_id=call.id,
                    content=result.content,
                )
                messages.append(tool_message)
                self.memory.conversation.add(tool_message)
                self.memory.observations.set(call.id, result.content)
                self._save_memory()

            reflection = self.critic.reflect(messages, latest_observation)
            plan = self.planner.mark_progress(plan, reflection.progress)
            yield Event(type=EventType.REFLECTION, message=reflection.progress, payload=reflection.model_dump())
            self.memory.conversation.compact()
            self._save_memory()

        plan = self.planner.block(plan, "Maximum iterations reached before completion.")
        self._save_memory()
        yield Event(type=EventType.COMPLETE, message=plan.impossible_reason or "Stopped.", payload=plan.model_dump())
