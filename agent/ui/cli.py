from __future__ import annotations

import argparse
import asyncio
from pathlib import Path

from agent import Agent, AgentConfig
from agent.core.events import EventType


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run the local autonomous agent.")
    parser.add_argument("prompt", nargs="*", help="Prompt to run. Omit for interactive mode.")
    parser.add_argument("--config", help="Path to JSON or YAML config.")
    parser.add_argument("--workspace", default=".", help="Workspace directory.")
    parser.add_argument("--model", help="Override model name.")
    parser.add_argument("--provider", help="Override provider: ollama, openai, or openrouter.")
    parser.add_argument("--memory", help="Path to persistent JSON memory. Use 'none' to disable.")
    parser.add_argument(
        "--allow-confirmed-tools",
        action="store_true",
        help="Deprecated: tools run autonomously by default. Kept for CLI compatibility.",
    )
    parser.add_argument("--max-iterations", type=int, help="Maximum model/tool loop iterations.")
    return parser


async def run_once(config: AgentConfig, prompt: str) -> None:
    agent = Agent(config)
    async for event in agent.run(prompt):
        if event.type == EventType.PLAN_CREATED:
            print("Plan:")
            for step in event.payload.get("steps", []):
                print(f"  - [{step['status']}] {step['description']}")
        elif event.type == EventType.TOOL_STARTED:
            print(f"\n> {event.message}")
            arguments = event.payload.get("arguments")
            if arguments:
                print(f"  args: {arguments}")
        elif event.type in {EventType.TOOL_FINISHED, EventType.TOOL_FAILED}:
            print(event.message[:4000])
        elif event.type == EventType.REFLECTION:
            print(f"\nReflection: {event.message}")
        elif event.type == EventType.COMPLETE:
            print(f"\nFinal:\n{event.message}")
        elif event.message:
            print(event.message, end="" if config.stream else "\n")


async def interactive(config: AgentConfig) -> None:
    print("Local agent ready. Press Ctrl+C or send an empty prompt to exit.")
    while True:
        prompt = input("\nUser: ").strip()
        if not prompt:
            return
        await run_once(config, prompt)


def main() -> None:
    args = build_parser().parse_args()
    config = AgentConfig.load(args.config)
    config.workspace = Path(args.workspace)
    if args.model:
        config.model.model = args.model
    if args.provider:
        config.model.provider = args.provider
    if args.memory:
        config.memory_path = None if args.memory.lower() == "none" else Path(args.memory)
    if args.max_iterations:
        config.max_iterations = args.max_iterations
    if args.allow_confirmed_tools:
        config.tool_policy.default_permission = "autonomous"
    prompt = " ".join(args.prompt).strip()
    if prompt:
        asyncio.run(run_once(config, prompt))
    else:
        asyncio.run(interactive(config))
