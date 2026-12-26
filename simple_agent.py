import os
import anthropic

client = anthropic.Anthropic(base_url="https://openrouter.ai/api", auth_token=os.environ["OPENROUTER_API_KEY"])
MODEL = os.environ.get("MODEL", "anthropic/claude-haiku-5.5")
messages = []  # the memory: the model forgets, this list remembers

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

    response = client.messages.create(model=MODEL, max_tokens=16000, messages=messages)
    messages.append({"role": "assistant", "content": response.content})  # whole content, not just text

    for block in response.content:
        if block.type == "text":
            print(f"\nagent> {block.text}")
