"""CLI entry point: ask the user for a sentence with {placeholder} tokens and
let the agent resolve them using the dynamic csv/json/xml tools.
"""

from __future__ import annotations

import asyncio

from agent import build_placeholder_agent


async def main() -> None:
    print("Placeholder Resolver Agent (Microsoft Agent Framework)")
    print("Enter a sentence containing {placeholder} tokens, e.g.:")
    print("  Employee {employee_name} (id E102) reports to {manager_name} in {department_name}.")
    print()
    user_text = input("Your sentence: ").strip()
    if not user_text:
        print("No input provided, exiting.")
        return

    agent = build_placeholder_agent()
    session = agent.create_session()

    text = user_text
    while True:
        result = await agent.run(text, session=session)
        reply = str(result)
        print(f"\nAgent: {reply}\n")

        # If the agent still needs info, it will ask a question; keep the
        # conversation going until it produces the final resolved sentence.
        if "{" not in reply and "}" not in reply and not reply.strip().endswith("?"):
            break

        follow_up = input("You: ").strip()
        if not follow_up:
            break
        text = follow_up


if __name__ == "__main__":
    asyncio.run(main())
