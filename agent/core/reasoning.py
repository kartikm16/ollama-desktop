from __future__ import annotations

from pydantic import BaseModel

from agent.core.messages import Message


class Reflection(BaseModel):
    progress: str
    missing_information: str | None = None
    next_action: str | None = None
    is_complete: bool = False


class SelfCritic:
    def reflect(self, messages: list[Message], latest_observation: str | None = None) -> Reflection:
        if latest_observation:
            lowered = latest_observation.lower()
            if any(token in lowered for token in ["traceback", "error", "failed", "permission denied"]):
                return Reflection(
                    progress="The last action failed and needs repair.",
                    missing_information=latest_observation[:500],
                    next_action="Inspect the error, adjust inputs, and retry only if safe.",
                )
        if messages and messages[-1].role == "assistant" and not messages[-1].tool_calls:
            return Reflection(progress="The assistant produced a final response.", is_complete=True)
        return Reflection(progress="Continuing execution loop.", next_action="Select the next useful tool or final answer.")
