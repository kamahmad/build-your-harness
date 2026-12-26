MAX_STEPS = 25                                  # stop runaway loops
MAX_TOKENS = 300_000                            # stop runaway cost
ASK_FIRST = {"write_file", "bash"}              # anything that changes things


# Reads run freely; changes need your permission
def allowed(name, args):
    if name not in ASK_FIRST:
        return True
    return input(f"  Allow {name} {args}? [y/N] ").strip().lower() == "y"
