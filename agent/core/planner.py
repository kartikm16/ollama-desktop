from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field


class StepStatus(str, Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETE = "complete"
    BLOCKED = "blocked"


class PlanStep(BaseModel):
    id: int
    description: str
    status: StepStatus = StepStatus.PENDING
    depends_on: list[int] = Field(default_factory=list)


class Plan(BaseModel):
    goal: str
    steps: list[PlanStep] = Field(default_factory=list)
    done: bool = False
    impossible_reason: str | None = None


class Planner:
    """Small deterministic planner used as scaffolding around model reasoning."""

    def create_plan(self, goal: str) -> Plan:
        chunks = [part.strip(" .") for part in goal.replace("\n", ". ").split(".") if part.strip()]
        if not chunks:
            chunks = [goal.strip() or "Clarify the requested objective"]
        steps = [
            PlanStep(id=1, description="Understand the objective and constraints."),
            PlanStep(id=2, description="Choose and execute the next useful action.", depends_on=[1]),
            PlanStep(id=3, description="Observe results and revise the plan.", depends_on=[2]),
            PlanStep(id=4, description="Verify completion and produce the final answer.", depends_on=[3]),
        ]
        if len(chunks) > 1:
            steps.insert(1, PlanStep(id=5, description=f"Address requested work: {'; '.join(chunks[:4])}.", depends_on=[1]))
        return Plan(goal=goal, steps=steps)

    def mark_progress(self, plan: Plan, summary: str) -> Plan:
        for step in plan.steps:
            if step.status in {StepStatus.PENDING, StepStatus.IN_PROGRESS}:
                step.status = StepStatus.COMPLETE
                break
        if "final" in summary.lower() or all(step.status == StepStatus.COMPLETE for step in plan.steps):
            plan.done = True
        return plan

    def block(self, plan: Plan, reason: str) -> Plan:
        plan.impossible_reason = reason
        for step in plan.steps:
            if step.status != StepStatus.COMPLETE:
                step.status = StepStatus.BLOCKED
                break
        return plan
