"""Small helpers for printing tables and reading validated user input."""


def print_table(rows, columns, title=None):
    """Print a list of dicts as a simple text table."""
    if title:
        print(f"\n=== {title} ===")
    if not rows:
        print("(no records)")
        return
    text_rows = [[_fmt(row.get(col, "")) for col in columns] for row in rows]
    widths = [max(len(col), *(len(r[i]) for r in text_rows)) for i, col in enumerate(columns)]
    line = "+".join("-" * (w + 2) for w in widths)
    print(line)
    print("|".join(f" {col:<{w}} " for col, w in zip(columns, widths)))
    print(line)
    for r in text_rows:
        print("|".join(f" {val:<{w}} " for val, w in zip(r, widths)))
    print(line)
    print(f"{len(rows)} record(s)")


def _fmt(value):
    if hasattr(value, "strftime"):
        return value.strftime("%Y-%m-%d")
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value)


def ask_text(prompt, default, allowed=None):
    """Ask for text; Enter keeps the default. If `allowed` is given, the answer must be one of them."""
    while True:
        answer = input(f"{prompt} [{default}]: ").strip() or default
        if allowed is None:
            return answer
        for option in allowed:
            if option.lower() == answer.lower():
                return option
        print(f"  Invalid choice. Allowed values: {', '.join(map(str, allowed))}")


def ask_number(prompt, default, minimum=None, maximum=None, cast=int):
    """Ask for a number within an optional range; Enter keeps the default."""
    while True:
        raw = input(f"{prompt} [{default}]: ").strip() or str(default)
        try:
            value = cast(raw)
        except ValueError:
            print("  Please enter a valid number.")
            continue
        if (minimum is not None and value < minimum) or (maximum is not None and value > maximum):
            print(f"  Value must be between {minimum} and {maximum}.")
            continue
        return value


def ask_yes_no(prompt, default="n"):
    return ask_text(prompt + " (y/n)", default, ["y", "n"]) == "y"
