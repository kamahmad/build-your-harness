CACHE = {"cache_control": {"type": "ephemeral"}}  # repeated history at a tenth of the price
MAX_CHARS = 12_000                                # longest tool output we keep
COMPACT_AT = 4_000                                # low for the demo; real harnesses use ~90,000

ASK_FOR_SUMMARY = (
    "Summarise our conversation so far for yourself: the task, what you found, "
    "what you changed and what is left. Reply in plain text only, without tools."
)


# Keep head and tail; errors live at the end
def trim(text):
    if len(text) <= MAX_CHARS:
        return text
    half = MAX_CHARS // 2
    return f"{text[:half]}\n[... {len(text) - MAX_CHARS:,} chars cut ...]\n{text[-half:]}"


# Too big? The model summarises, the summary replaces the history
def compact(messages, tokens, call):
    if tokens < COMPACT_AT:
        return messages
    print(f"[compacting] context is {tokens:,} tokens, over {COMPACT_AT:,}. Summarising...")
    response = call(messages + [{"role": "user", "content": ASK_FOR_SUMMARY}])
    summary = "".join(block.text for block in response.content if block.type == "text")
    if not summary:
        return messages
    print(f"[compacted] {tokens:,} tokens -> {response.usage.output_tokens:,} token summary")
    return [
        {"role": "user", "content": f"Summary of our conversation so far:\n{summary}"},
        {"role": "assistant", "content": "Got it."},
    ]
