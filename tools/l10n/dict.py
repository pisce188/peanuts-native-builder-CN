"""Translation catalogs (TSV) and the generated QML dictionary."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Pattern, Tuple


class CatalogError(ValueError):
    """A translation catalog is malformed."""


@dataclass
class Rule:
    source: str
    replacement: str
    compiled: Pattern[str] = field(repr=False, default=None)  # type: ignore[assignment]

    def apply(self, text: str, translate=None) -> Optional[str]:
        match = self.compiled.search(text)
        if match is None:
            return None
        return _expand(self.replacement, match, translate)


@dataclass
class Catalog:
    exact: Dict[str, str]
    rules: List[Rule]
    exact_path: Optional[Path] = None
    patterns_path: Optional[Path] = None

    def translate(self, text: str, depth: int = 2) -> str:
        if text in self.exact:
            return self.exact[text]
        for rule in self.rules:
            replaced = rule.apply(
                text,
                lambda value: self.translate(value, depth - 1) if depth > 0 and value != text else value,
            )
            if replaced is not None:
                return replaced
        return text


_JS_REPLACEMENT = re.compile(r"\$(?:(\d+)|(\$))")


def _expand(replacement: str, match: "re.Match[str]", translate=None) -> str:
    """Apply JavaScript-style replacement text ($1, $2, $$).

    Captured groups are passed through ``translate`` when one is supplied, which
    mirrors the QML runtime's nested translation of embedded messages/names.
    """
    def repl(m: "re.Match[str]") -> str:
        if m.group(2) is not None:
            return "$"
        group = int(m.group(1))
        if group == 0:
            return match.group(0)
        if group <= (match.re.groups or 0):
            value = match.group(group)
            if value is None:
                return ""
            if translate is not None:
                return translate(value)
            return value
        return m.group(0)

    return _JS_REPLACEMENT.sub(repl, replacement)


def _check_rule_source(source: str, path: Path, line: int) -> None:
    if not source:
        raise CatalogError("%s:%d: empty pattern" % (path, line))
    try:
        re.compile(source)
    except re.error as exc:
        raise CatalogError("%s:%d: invalid pattern %r: %s" % (path, line, source, exc)) from exc


def _check_replacement(source: str, replacement: str, path: Path, line: int) -> None:
    # Only $1..$9+ and $$ are meaningful to the QML runtime; reject other $ uses
    # early so a translator does not accidentally ship a literal "$" mistake.
    for m in re.finditer(r"\$", replacement):
        tail = replacement[m.end() :]
        if tail.startswith("$"):
            continue
        if not tail[:1].isdigit():
            raise CatalogError(
                "%s:%d: replacement %r uses '$' that is neither $1 nor $$"
                % (path, line, replacement)
            )
    groups = re.compile(source).groups
    for m in _JS_REPLACEMENT.finditer(replacement):
        if m.group(1) is not None:
            number = int(m.group(1))
            if number > groups and number != 0:
                raise CatalogError(
                    "%s:%d: replacement %r refers to group $%d but the pattern has %d"
                    % (path, line, replacement, number, groups)
                )


def read_exact(path: Path) -> Dict[str, str]:
    entries: Dict[str, str] = {}
    if not path.exists():
        return entries
    for lineno, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        fields = raw.split("\t")
        if len(fields) != 2:
            raise CatalogError(
                "%s:%d: expected 'English<TAB>Chinese', got %d columns"
                % (path, lineno, len(fields))
            )
        source, translation = fields
        if not source:
            raise CatalogError("%s:%d: empty English text" % (path, lineno))
        if source in entries:
            raise CatalogError("%s:%d: duplicate English text %r" % (path, lineno, source))
        entries[source] = translation
    return entries


def read_patterns(path: Path) -> List[Rule]:
    rules: List[Rule] = []
    if not path.exists():
        return rules
    seen: Dict[str, int] = {}
    for lineno, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        fields = raw.split("\t")
        if len(fields) != 2:
            raise CatalogError(
                "%s:%d: expected 'pattern<TAB>replacement', got %d columns"
                % (path, lineno, len(fields))
            )
        source, replacement = fields
        _check_rule_source(source, path, lineno)
        _check_replacement(source, replacement, path, lineno)
        if source in seen:
            raise CatalogError(
                "%s:%d: duplicate pattern %r (first on line %d)"
                % (path, lineno, source, seen[source])
            )
        seen[source] = lineno
        # The QML runtime uses /source/g.  Python's engine is only used by the
        # tooling/tests; keep the source simple enough that both agree.
        compiled = re.compile(source)
        rules.append(Rule(source=source, replacement=replacement, compiled=compiled))
    return rules


def load_catalog(exact_path: Path, patterns_path: Path) -> Catalog:
    return Catalog(
        exact=read_exact(exact_path),
        rules=read_patterns(patterns_path),
        exact_path=exact_path,
        patterns_path=patterns_path,
    )


def write_exact(path: Path, entries: Dict[str, str]) -> None:
    """Write the exact catalog, keeping its comments and ordering.

    Existing lines stay in place so translation diffs are small.  New entries
    are appended at the end under a short marker.
    """
    existing_lines: List[str] = []
    existing_keys: List[str] = []
    if path.exists():
        for raw in path.read_text(encoding="utf-8").splitlines():
            if not raw.strip() or raw.lstrip().startswith("#"):
                existing_lines.append(raw)
                continue
            fields = raw.split("\t")
            if len(fields) != 2:
                raise CatalogError("%s: can't rewrite malformed line %r" % (path, raw))
            existing_lines.append(raw)
            existing_keys.append(fields[0])
    new_keys = [key for key in entries if key not in set(existing_keys)]
    if new_keys:
        if existing_lines and existing_lines[-1].strip():
            existing_lines.append("")
        existing_lines.append("# 新增词条（等待翻译）")
        for key in new_keys:
            existing_lines.append(key + "\t" + entries[key])
    text = "\n".join(existing_lines).rstrip("\n") + "\n"
    path.write_text(text, encoding="utf-8")


def qml_string(value: str) -> str:
    """A JavaScript/QML string literal."""
    return json.dumps(value, ensure_ascii=False)


def zh_dict_qml(catalog: Catalog) -> str:
    lines: List[str] = [
        "// Generated by tools/l10n/sync.py from l10n/zh_CN.tsv and l10n/zh_CN.patterns.tsv.",
        "// Do not edit by hand; edit the TSV files and run the sync tool again.",
        "pragma Singleton",
        "import QtQuick",
        "",
        "QtObject {",
        "    readonly property var exact: ({",
    ]
    items = list(catalog.exact.items())
    for index, (source, translation) in enumerate(items):
        comma = "," if index + 1 < len(items) else ""
        lines.append("        %s: %s%s" % (qml_string(source), qml_string(translation), comma))
    lines.append("    })")
    lines.append("    readonly property var patterns: [")
    for index, rule in enumerate(catalog.rules):
        comma = "," if index + 1 < len(catalog.rules) else ""
        lines.append(
            "        [new RegExp(%s, \"g\"), %s]%s"
            % (qml_string(rule.source), qml_string(rule.replacement), comma)
        )
    lines.append("    ]")
    lines.append("}")
    lines.append("")
    return "\n".join(lines)
