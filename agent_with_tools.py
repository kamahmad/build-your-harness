import os
import sys
from pathlib import Path

import anthropic

from tools import TOOLS

os.chdir(sys.argv[1] if len(sys.argv) > 1 else ".")  # work inside this project

client = anthropic.Anthropic(base_url="https://openrouter.ai/api", auth_token=os.environ["OPENROUTER_API_KEY"])
MODEL = os.environ.get("MODEL", "anthropic/claude-haiku-5.5")
RULES = Path("AGENTS.md").read_text() if Path("AGENTS.md").exists() else anthropic.omit
messages = []  # the memory


# Run one tool; errors go back to the model as results
def run(block):
    try:
        output = TOOLS[block.name]["run"](**block.input)
        return {"type": "tool_result", "tool_use_id": block.id, "content": output}
    except Exception as e:
        return {"type": "tool_result", "tool_use_id": block.id, "content": f"Error: {e}", "is_error": True}


# Outer loop: you
while True:
    try:
        prompt = input("\nuser> ")
    except (KeyboardInterrupt, EOFError):
        break
    if prompt.strip() == "exit":
        break
    if not prompt.strip():
        continue
    messages.append({"role": "user", "content": prompt})

    # Inner loop: the agent
    while True:
        response = client.messages.create(
            model=MODEL,
            max_tokens=16000,
            system=RULES,
            messages=messages,
            tools=[tool["schema"] for tool in TOOLS.values()],
        )
        messages.append({"role": "assistant", "content": response.content})

        for block in response.content:
            if block.type == "text":
                print(f"\nagent> {block.text}")
            if block.type == "tool_use":
                print(f"  -> {block.name}({block.input})")

        # No tool asked for: the agent is done
        if response.stop_reason != "tool_use":
            break
        messages.append({"role": "user", "content": [run(b) for b in response.content if b.type == "tool_use"]})
