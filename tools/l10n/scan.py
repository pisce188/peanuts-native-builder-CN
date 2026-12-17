"""Small Rust string-literal scanner used to flag new UI messages.

It is deliberately conservative: only ordinary and raw string literals are
returned, comments and char literals are skipped.  Callers apply their own
heuristic, because most Rust strings are logs, paths or command arguments.
"""

from __future__ import annotations

from typing import List, Optional, Tuple


def _skip_line_comment(text: str, i: int) -> int:
    j = text.find("\n", i)
    return len(text) if j < 0 else j


def _skip_block_comment(text: str, i: int) -> int:
    depth = 1
    j = i + 2
    n = len(text)
    while j < n and depth:
        if text.startswith("/*", j):
            depth += 1
            j += 2
        elif text.startswith("*/", j):
            depth -= 1
            j += 2
        else:
            j += 1
    return j


def _char_literal_end(text: str, i: int) -> int:
    """Return end index of a char literal, or i if this is not one."""
    n = len(text)
    if i + 1 >= n or text[i] != "'":
        return i
    j = i + 1
    if text[j] == "\\":
        j += 2
        if j <= n and text[j - 1] == "u" and j < n and text[j] == "{":
            k = text.find("}", j)
            if k < 0:
                return i
            j = k + 1
    else:
        j += 1
    if j < n and text[j] == "'":
        return j + 1
    return i


def _quoted(text: str, quote: int) -> Tuple[str, int]:
    """Read a normal quoted literal starting at the opening quote."""
    n = len(text)
    j = quote + 1
    buf: List[str] = []
    while j < n:
        if text[j] == "\\":
            buf.append(text[j : j + 2])
            j += 2
            continue
        if text[j] == '"':
            return "".join(buf), j + 1
        buf.append(text[j])
        j += 1
    return "".join(buf), n


def _raw_string(text: str, i: int) -> Optional[Tuple[str, int]]:
    """Try r"...", r#"..."#, br"...", cr"...".  Return (value, end) or None."""
    r = i
    if text[i] in "bc" and i + 1 < len(text) and text[i + 1] == "r":
        r = i + 1
    elif text[i] != "r":
        return None
    if r > i and i > 0 and (text[i - 1].isalnum() or text[i - 1] == "_"):
        return None  # identifier tail, e.g. "foo br..."
    j = r + 1
    hashes = 0
    while j < len(text) and text[j] == "#":
        hashes += 1
        j += 1
    if j >= len(text) or text[j] != '"':
        return None
    close = '"' + "#" * hashes
    k = text.find(close, j + 1)
    if k < 0:
        return None
    return text[j + 1 : k], k + len(close)


def rust_literals(text: str) -> List[Tuple[int, str]]:
    out: List[Tuple[int, str]] = []
    i = 0
    n = len(text)
    base = 0          # offset whose line number is `base_line`
    base_line = 1

    def line_at(offset: int) -> int:
        return base_line + text.count("\n", base, offset)

    def advance_line(end: int) -> None:
        nonlocal base, base_line
        base = end
        base_line = base_line + text.count("\n", base, end)

    while i < n:
        c = text[i]
        if text.startswith("//", i):
            i = _skip_line_comment(text, i)
            continue
        if text.startswith("/*", i):
            end = _skip_block_comment(text, i)
            advance_line(end)
            i = end
            continue
        # Raw strings (r#, br#, cr#).  Only try when the prefix can start a
        # literal, so a random identifier starting with r does not swallow text.
        if c in "bcr" and (i == 0 or not (text[i - 1].isalnum() or text[i - 1] == "_")):
            raw = _raw_string(text, i)
            if raw is not None:
                value, end = raw
                out.append((line_at(i), value))
                advance_line(end)
                i = end
                continue
        # Byte / C string prefix before an ordinary quoted string.
        if c in "bc" and i + 1 < n and text[i + 1] == '"':
            value, end = _quoted(text, i + 1)
            out.append((line_at(i), value))
            advance_line(end)
            i = end
            continue
        if c == '"':
            value, end = _quoted(text, i)
            out.append((line_at(i), value))
            advance_line(end)
            i = end
            continue
        if c == "'":
            end = _char_literal_end(text, i)
            if end > i:
                advance_line(end)
                i = end
                continue
        i += 1
    return out
