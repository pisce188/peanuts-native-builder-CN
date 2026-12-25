"""QML source scanner for the Simplified Chinese overlay.

The overlay keeps the upstream QML tree untouched.  Instead, sync.py reads
``gui/qml`` and writes a translated copy to ``gui/qml-zh``.  This module knows
enough of QML to:

* find property bindings of display components (``Words { text: ... }`` etc.);
* wrap those expressions in ``Tr.t(...)`` without touching comments or strings;
* collect the English literals that need a dictionary entry.

Only the stdlib is used, and the code targets Python 3.9+.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Optional, Sequence, Set, Tuple


# Properties wrapped at the call site.  Components such as Push/Setting/Choice
# draw their words through a Words child; those Words bindings are wrapped by
# the generic Words rule, so the component props do not need a call-site edit.
WRAP_RULES: Dict[str, Set[str]] = {
    "Words": {"text"},
    "Section": {"text"},
    "Chip": {"text"},
    "Window": {"title"},
    "ApplicationWindow": {"title"},
    "FileDialog": {"title"},
    "FolderDialog": {"title"},
    "Field": {"hint"},
    "TextField": {"placeholderText"},
}

# Properties that feed English text into a display component.  They are not
# wrapped at the call site (the component's own Words binding does that), but
# their literals must be in the dictionary.  The catalog also covers string
# arrays such as Choice/Segmented choices so new labels are not missed.
FORWARD_RULES: Dict[str, Set[str]] = {
    "Setting": {"title", "value"},
    "Toggle": {"title", "onText", "offText"},
    "Push": {"text", "tip"},
    "Notice": {"title", "advice"},
    "Choice": {"title", "none", "choices"},
    "Segmented": {"choices"},
    "Field": {"label"},
}

ATTACHED_RULES = {("ToolTip", "text"), ("Accessible", "name")}

IDENT_START = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ_$")
IDENT_CONT = IDENT_START | set("0123456789")

# Tokens after which a newline does not end a binding expression, and tokens
# that continue the previous line when they begin the next one.
CONT_AFTER_PUNCT = set("+-*/%&|^=!<>?,:")
CONT_BEFORE_PUNCT = set(".?:+-*/%&|^=<>!,)]}")
CONT_AFTER_KEYWORDS = {"in", "instanceof", "new", "typeof", "void", "delete", "await", "return", "of"}
CONT_BEFORE_KEYWORDS = {"in", "instanceof"}

_IDENT_RE = re.compile(r"[A-Za-z_$][A-Za-z0-9_$]*")


class QmlParseError(ValueError):
    """A source file could not be scanned safely."""


@dataclass
class Token:
    kind: str  # ident, string, template, number, punct, newline
    value: str
    start: int
    end: int


@dataclass
class Edit:
    start: int
    end: int
    prop: str
    type_name: str
    line: int
    expression: str
    wrapped: bool = True

    def apply(self, text: str) -> str:
        return text[: self.start] + "Tr.t(" + text[self.start : self.end] + ")" + text[self.end :]


@dataclass
class Analysis:
    text: str
    edits: List[Edit] = field(default_factory=list)
    static_keys: Set[str] = field(default_factory=set)
    dynamic: List[Edit] = field(default_factory=list)


def tokenize(text: str) -> List[Token]:
    """Tokenize QML/JS enough to balance delimiters and read bindings."""
    tokens: List[Token] = []
    i = 0
    n = len(text)
    while i < n:
        c = text[i]
        if c in " \t\r\f\v":
            i += 1
            continue
        if c == "\n":
            tokens.append(Token("newline", "\n", i, i + 1))
            i += 1
            continue
        if c == "/" and i + 1 < n and text[i + 1] == "/":
            j = text.find("\n", i + 2)
            if j == -1:
                j = n
            i = j
            continue
        if c == "/" and i + 1 < n and text[i + 1] == "*":
            j = text.find("*/", i + 2)
            if j == -1:
                raise QmlParseError("unterminated block comment at offset %d" % i)
            j += 2
            if "\n" in text[i:j]:
                # Keep a line boundary for the expression-end heuristic.
                tokens.append(Token("newline", "\n", i, i))
            i = j
            continue
        if c in ('"', "'"):
            quote = c
            j = i + 1
            while j < n:
                if text[j] == "\\":
                    j += 2
                    continue
                if text[j] == quote:
                    j += 1
                    break
                if text[j] == "\n":
                    break
                j += 1
            tokens.append(Token("string", text[i:j], i, j))
            i = j
            continue
        if c == "`":
            j = i + 1
            while j < n:
                if text[j] == "\\":
                    j += 2
                    continue
                if text[j] == "`":
                    j += 1
                    break
                j += 1
            tokens.append(Token("template", text[i:j], i, j))
            i = j
            continue
        if c in IDENT_START:
            j = i + 1
            while j < n and text[j] in IDENT_CONT:
                j += 1
            tokens.append(Token("ident", text[i:j], i, j))
            i = j
            continue
        if c.isdigit():
            j = i + 1
            while j < n and (text[j].isalnum() or text[j] in ".xX_"):
                j += 1
            tokens.append(Token("number", text[i:j], i, j))
            i = j
            continue
        tokens.append(Token("punct", c, i, i + 1))
        i += 1
    return tokens


def _next_significant(tokens: Sequence[Token], i: int) -> int:
    while i < len(tokens) and tokens[i].kind == "newline":
        i += 1
    return i


def _continues_after(token: Token) -> bool:
    if token.kind == "punct" and token.value in CONT_AFTER_PUNCT:
        return True
    if token.kind == "ident" and token.value in CONT_AFTER_KEYWORDS:
        return True
    return False


def _continues_before(token: Token) -> bool:
    if token.kind == "punct" and token.value in CONT_BEFORE_PUNCT:
        return True
    if token.kind == "ident" and token.value in CONT_BEFORE_KEYWORDS:
        return True
    return False


def expression_range(tokens: Sequence[Token], start: int) -> Optional[Tuple[int, int]]:
    """Return (first, last) token indices of the expression after a colon.

    QML ends a property binding at a newline once delimiters are balanced,
    unless the expression visibly continues (an operator, a ternary branch, a
    chained call).  That is the same shape the upstream QML uses throughout.
    """
    i = start
    while i < len(tokens) and tokens[i].kind == "newline":
        i += 1
    if i >= len(tokens):
        return None
    first: Optional[int] = None
    last: Optional[int] = None
    depth = 0
    while i < len(tokens):
        tok = tokens[i]
        if tok.kind == "newline":
            if depth == 0 and last is not None:
                if not _continues_after(tokens[last]):
                    j = _next_significant(tokens, i + 1)
                    if j >= len(tokens):
                        break
                    if not _continues_before(tokens[j]):
                        break
            i += 1
            continue
        v = tok.value
        if tok.kind == "punct":
            if v in "([{":
                depth += 1
                if first is None:
                    first = i
                last = i
                i += 1
                continue
            if v in ")]}":
                if depth == 0:
                    break
                depth -= 1
                last = i
                i += 1
                continue
            if v == ";" and depth == 0:
                break
        if first is None:
            first = i
        last = i
        i += 1
    if first is None or last is None:
        return None
    return first, last


def _decode_string(raw: str) -> Optional[str]:
    if len(raw) < 2:
        return None
    quote = raw[0]
    if raw[-1] != quote:
        return None
    body = raw[1:-1]
    if quote == '"':
        try:
            return json.loads(raw)
        except Exception:
            return body
    # Single-quoted JS string: handle the escapes QML files use.
    out: List[str] = []
    i = 0
    while i < len(body):
        c = body[i]
        if c != "\\":
            out.append(c)
            i += 1
            continue
        i += 1
        if i >= len(body):
            break
        esc = body[i]
        mapping = {"n": "\n", "t": "\t", "r": "\r", "b": "\b", "f": "\f", "v": "\v", "0": "\0"}
        if esc in mapping:
            out.append(mapping[esc])
            i += 1
        elif esc == "u" and i + 4 < len(body):
            try:
                out.append(chr(int(body[i + 1 : i + 5], 16)))
            except ValueError:
                out.append("\\u")
            i += 5
        elif esc == "x" and i + 2 < len(body):
            try:
                out.append(chr(int(body[i + 1 : i + 3], 16)))
            except ValueError:
                out.append("\\x")
            i += 3
        else:
            out.append(esc)
            i += 1
    return "".join(out)


def _literal_from_tokens(tokens: Sequence[Token]) -> Optional[str]:
    if len(tokens) == 1 and tokens[0].kind == "string":
        return _decode_string(tokens[0].value)
    if len(tokens) == 1 and tokens[0].kind == "template":
        raw = tokens[0].value
        if raw.startswith("`") and raw.endswith("`") and "${" not in raw:
            return raw[1:-1]
    return None


def _strip_outer_parens(tokens: List[Token]) -> List[Token]:
    while len(tokens) >= 2 and tokens[0].value == "(":
        depth = 0
        closes_at = None
        for i, t in enumerate(tokens):
            if t.value == "(":
                depth += 1
            elif t.value == ")":
                depth -= 1
                if depth == 0:
                    closes_at = i
                    break
        if closes_at != len(tokens) - 1:
            break
        tokens = tokens[1:-1]
    return tokens


def _split_ternary(tokens: List[Token]) -> Optional[Tuple[List[Token], List[Token]]]:
    """For a top-level ``cond ? a : b`` return (a, b) tokens."""
    depth = 0
    questions = 0
    colon_at: Optional[int] = None
    question_at: Optional[int] = None
    for i, t in enumerate(tokens):
        v = t.value
        if v in "([{":
            depth += 1
        elif v in ")]}":
            depth -= 1
        elif depth == 0 and v == "?":
            questions += 1
            if question_at is None:
                question_at = i
        elif depth == 0 and v == ":" and question_at is not None:
            questions -= 1
            if questions == 0:
                colon_at = i
                break
    if question_at is None or colon_at is None:
        return None
    return tokens[question_at + 1 : colon_at], tokens[colon_at + 1 :]


def static_keys(expression: str) -> Set[str]:
    """String results an expression can statically produce.

    Plain literals and the branches of a top-level ternary are returned.  A
    concatenation is dynamic and returns nothing; sync.py lists it so patterns
    can be written for it.
    """
    toks = [t for t in tokenize(expression) if t.kind != "newline"]
    keys: Set[str] = set()
    _collect_keys(_strip_outer_parens(toks), keys)
    return keys


def _collect_keys(tokens: List[Token], keys: Set[str]) -> None:
    literal = _literal_from_tokens(tokens)
    if literal is not None:
        keys.add(literal)
        return
    parts = _split_ternary(tokens)
    if parts is not None:
        a, b = parts
        _collect_keys(_strip_outer_parens(a), keys)
        _collect_keys(_strip_outer_parens(b), keys)
        return
    # ``a || b`` / ``a && b`` can fall back to a literal; collect literal sides.
    depth = 0
    for i, t in enumerate(tokens):
        if t.value in "([{":
            depth += 1
        elif t.value in ")]}":
            depth -= 1
        elif depth == 0 and t.kind == "punct" and t.value in "|&":
            _collect_keys(_strip_outer_parens(tokens[:i]), keys)
            _collect_keys(_strip_outer_parens(tokens[i + 1 :]), keys)
            return


def _line_of(text: str, offset: int) -> int:
    return text.count("\n", 0, offset) + 1


def _brace_pairs(tokens: Sequence[Token]) -> Dict[int, int]:
    stack: List[int] = []
    pairs: Dict[int, int] = {}
    for i, t in enumerate(tokens):
        if t.kind != "punct":
            continue
        if t.value == "{":
            stack.append(i)
        elif t.value == "}":
            if not stack:
                raise QmlParseError("unmatched '}' at offset %d" % t.start)
            open_i = stack.pop()
            pairs[open_i] = i
    if stack:
        raise QmlParseError("unmatched '{' at offset %d" % tokens[stack[-1]].start)
    return pairs


def _object_blocks(tokens: Sequence[Token], type_names: Iterable[str]) -> List[Tuple[str, int, int]]:
    names = set(type_names)
    pairs = _brace_pairs(tokens)
    blocks: List[Tuple[str, int, int]] = []
    for i, t in enumerate(tokens):
        if t.kind != "ident" or t.value not in names:
            continue
        j = _next_significant(tokens, i + 1)
        if j < len(tokens) and tokens[j].value == "{" and j in pairs:
            blocks.append((t.value, j, pairs[j]))
    return blocks


def _walk_direct_properties(
    tokens: Sequence[Token], open_i: int, close_i: int
) -> Iterable[Tuple[str, int, int, int]]:
    """Yield (property_path, colon_index, first, last) at an object's top level."""
    pairs = _brace_pairs(tokens)
    i = open_i + 1
    while i < close_i:
        t = tokens[i]
        if t.kind == "newline":
            i += 1
            continue
        if t.value == "{":
            # A child object / function block; its own bindings are scanned when
            # it is a target object.  Skip it here.
            i = pairs.get(i, close_i) + 1
            continue
        if t.kind == "ident":
            parts = [t.value]
            k = i + 1
            while (
                k + 1 < close_i
                and tokens[k].value == "."
                and tokens[k + 1].kind == "ident"
            ):
                parts.append(tokens[k + 1].value)
                k += 2
            if k < close_i and tokens[k].value == ":":
                rng = expression_range(tokens, k + 1)
                if rng is not None:
                    first, last = rng
                    yield ".".join(parts), k, first, last
                    i = last + 1
                    continue
                i = k + 1
                continue
        i += 1


def _choice_literals(expression: str) -> Set[str]:
    """String literals inside a choices model that are display labels.

    Object keys (``"key": w``, ``"label": w``) are skipped; single words such
    as System/Light/Dark are kept even though the general candidate heuristic
    excludes them.
    """
    toks = [t for t in tokenize(expression) if t.kind != "newline"]
    out: Set[str] = set()
    for i, t in enumerate(toks):
        if t.kind not in ("string", "template"):
            continue
        j = i + 1
        if j < len(toks) and toks[j].value == ":":
            continue  # JS object key
        value = _literal_from_tokens([t])
        if value is not None and re.search(r"[A-Za-z\u4e00-\u9fff]", value):
            out.add(value)
    return out


def looks_like_ui_text(value: str) -> bool:
    """Heuristic for a QML string literal that a translator should see."""
    if not value or len(value) > 160:
        return False
    # Concatenation fragments ("Building ", " is ready") are handled through
    # the dynamic-expression report, not as candidate UI labels.
    if value != value.strip():
        return False
    if not re.search(r"[A-Za-z\u4e00-\u9fff]", value):
        return False
    if any(ch in value for ch in "/\\") or "://" in value:
        return False
    if value.startswith(".") or value.endswith(".qml"):
        return False
    if re.fullmatch(r"[A-Za-z0-9_.:/@#%*+\-]+", value) and " " not in value:
        # Paths, ids, style keys and file names without a word boundary.
        if value.startswith(".") or "/" in value or "_" in value or value.lower() == value:
            return False
    if re.fullmatch(r"[0-9\s%.,:+-]+", value):
        return False
    if value.startswith("Qt.") or value.startswith("image://") or value.startswith("qrc:"):
        return False
    if value.lower() in {
        "true", "false", "null", "undefined", "system", "light", "dark", "reduce",
        "name", "key", "label", "text", "value", "title",
    }:
        return False
    if value[0].isupper() or " " in value or re.search(r"[\u4e00-\u9fff]", value):
        return True
    return False


def analyze(text: str) -> Analysis:
    """Find bindings to wrap and collect dictionary keys/dynamic expressions."""
    tokens = tokenize(text)
    result = Analysis(text=text)
    seen: Set[Tuple[str, int, int, int]] = set()

    def make_edit(type_name: str, prop: str, first: int, last: int, wrapped: bool) -> Optional[Edit]:
        key = (type_name, prop, first, last)
        if key in seen:
            return None
        seen.add(key)
        expr = text[tokens[first].start : tokens[last].end]
        edit = Edit(
            start=tokens[first].start,
            end=tokens[last].end,
            prop=prop,
            type_name=type_name,
            line=_line_of(text, tokens[first].start),
            expression=expr,
            wrapped=wrapped,
        )
        if wrapped:
            result.edits.append(edit)
        return edit

    # 1. Objects with rules: wrap display bindings and catalog forwarded props.
    rule_types = set(WRAP_RULES) | set(FORWARD_RULES)
    for type_name, open_i, close_i in _object_blocks(tokens, rule_types):
        for prop, _colon, first, last in _walk_direct_properties(tokens, open_i, close_i):
            if prop in WRAP_RULES.get(type_name, set()):
                expr = text[tokens[first].start : tokens[last].end]
                keys = static_keys(expr)
                # A block binding (``text: { if (...) return "..." }``) holds JS
                # statements, so it cannot be passed to Tr.t as one expression;
                # such bindings are translated by an anchored patch instead.
                block = expr.lstrip().startswith("{")
                edit = make_edit(type_name, prop, first, last, wrapped=not block)
                result.static_keys |= keys
                if not keys and edit is not None:
                    result.dynamic.append(edit)
            elif prop in FORWARD_RULES.get(type_name, set()):
                expr = text[tokens[first].start : tokens[last].end]
                if prop == "choices":
                    literals = _choice_literals(expr)
                    if literals:
                        result.static_keys |= literals
                    else:
                        edit = make_edit(type_name, prop, first, last, wrapped=False)
                        if edit is not None:
                            result.dynamic.append(edit)
                else:
                    keys = static_keys(expr)
                    if keys:
                        result.static_keys |= keys
                    else:
                        edit = make_edit(type_name, prop, first, last, wrapped=False)
                        if edit is not None:
                            result.dynamic.append(edit)

    # 2. Attached properties anywhere (ToolTip.text, Accessible.name).
    for i, t in enumerate(tokens):
        if t.kind != "ident":
            continue
        if i + 3 >= len(tokens):
            continue
        a, dot, b, colon = tokens[i], tokens[i + 1], tokens[i + 2], tokens[i + 3]
        if dot.value != "." or b.kind != "ident" or colon.value != ":":
            continue
        if (a.value, b.value) not in ATTACHED_RULES:
            continue
        rng = expression_range(tokens, i + 4)
        if rng is None:
            continue
        first, last = rng
        r1 = tokens[first].start
        r2 = tokens[last].end
        if any(not (r2 <= e.start or r1 >= e.end) for e in result.edits):
            continue
        expr = text[tokens[first].start : tokens[last].end]
        keys = static_keys(expr)
        edit = make_edit(a.value, b.value, first, last, wrapped=True)
        if keys:
            result.static_keys |= keys
        elif edit is not None:
            result.dynamic.append(edit)

    # Sort edits by position; wrapping several bindings in one file is safe if
    # their token ranges do not overlap.  (Ranges inside a property expression
    # are not generated by the rules above.)
    result.edits.sort(key=lambda e: e.start)
    for prev, cur in zip(result.edits, result.edits[1:]):
        if cur.start < prev.end:
            raise QmlParseError(
                "overlapping translation edits at offsets %d-%d and %d-%d"
                % (prev.start, prev.end, cur.start, cur.end)
            )
    result.dynamic.sort(key=lambda e: e.start)
    return result


def wrap_text(analysis: Analysis) -> str:
    text = analysis.text
    for edit in sorted(analysis.edits, key=lambda e: e.start, reverse=True):
        text = edit.apply(text)
    return text


def decode_string_literal(raw: str) -> str:
    value = _decode_string(raw)
    return raw if value is None else value
