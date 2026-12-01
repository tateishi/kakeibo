import re

DATE_RE = re.compile(
    r"""
    ^
    (?P<date>
    \d{4}[-/]\d{2}[-/]\d{2}
    )
    (?P<rest>
    .*
    )
    $
    """,
    re.VERBOSE,
)


def fmt(text: str) -> str:
    out: list[str] = []

    for line in text.splitlines():
        m = DATE_RE.match(line)
        if m is None:
            out.append(line)
            continue

        dt = m["date"]
        rest = m["rest"]
        dt = dt.replace("/", "-")
        out.append(f"{dt}{rest}")

    return "\n".join(out) + "\n"
