import os
import sys
from pathlib import Path

import anthropic

from tools import TOOLS
from guardrails import MAX_STEPS, MAX_TOKENS, allowed
from compaction import CACHE, trim, compact

os.chdir(sys.argv[1] if len(sys.argv) > 1 else ".")  # work inside this project

client = anthropic.Anthropic(base_url="https://openrouter.ai/api", auth_token=os.environ["OPENROUTER_API_KEY"])
MODEL = os.environ.get("MODEL", "anthropic/claude-haiku-5.5")
RULES = Path("AGENTS.md").read_text() if Path("AGENTS.md").exists() else anthropic.omit


# One model call with the whole history
def call(messages):
    return client.messages.create(
        model=MODEL,
        max_tokens=16000,
        system=RULES,
        messages=messages,
        tools=[tool["schema"] for tool in TOOLS.values()],
        **CACHE,
    )


# Run one tool; errors go back to the model as results
def run(block):
    result = {"type": "tool_result", "tool_use_id": block.id}
    if not allowed(block.name, block.input):
        return {**result, "content": "The user said no.", "is_error": True}
    try:
        return {**result, "content": trim(TOOLS[block.name]["run"](**block.input))}
    except Exception as e:
        return {**result, "content": f"Error: {e}", "is_error": True}


messages = []  # the memory
used = 0       # tokens this session
context = 0    # size of the last request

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
    messages = compact(messages, context, call)
    messages.append({"role": "user", "content": prompt})

    # Inner loop: the agent, at most MAX_STEPS times
    for step in range(MAX_STEPS):
        if used > MAX_TOKENS:
            print("[stopped] token budget used up")
            break
        response = call(messages)
        messages.append({"role": "assistant", "content": response.content})

        # Tokens and cost (Haiku 5.5 prices)
        u = response.usage
        cached = u.cache_read_input_tokens or 0
        written = u.cache_creation_input_tokens or 0
        context = u.input_tokens + cached + written
        used += context + u.output_tokens
        cost = (u.input_tokens * 0.10 + written * 0.125 + cached * 0.01 + u.output_tokens * 0.50) / 1_000_000
        print(f"[step {step + 1}] in {context:,} (cached {cached:,}) · out {u.output_tokens:,} · ${cost:.5f}")

        for block in response.content:
            if block.type == "text":
                print(f"\nagent> {block.text}")
            if block.type == "tool_use":
                print(f"  -> {block.name}({block.input})")

        # No tool asked for: the agent is done
        if response.stop_reason != "tool_use":
            break
        messages.append({"role": "user", "content": [run(b) for b in response.content if b.type == "tool_use"]})
    else:
        print(f"[stopped] hit {MAX_STEPS} steps")
