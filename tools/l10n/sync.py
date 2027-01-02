"""Build and maintain the Simplified Chinese QML overlay.

Usage (from the repository root):

    python3 -m tools.l10n.sync              # regenerate gui/qml-zh and print a report
    python3 -m tools.l10n.sync --check      # fail if the generated tree is stale
    python3 -m tools.l10n.sync --add-missing  # append new QML keys to l10n/zh_CN.tsv
    python3 -m tools.l10n.sync --strict     # also fail on untranslated QML keys

The upstream files in gui/qml are never modified.  Targets/environment changes
are applied to generated copies, so merging a new upstream release only needs a
re-run of this tool plus translations for the newly reported strings.
"""

from __future__ import annotations

import argparse
import re
import shutil
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Set, Tuple

from .dict import (
    Catalog,
    CatalogError,
    load_catalog,
    write_exact,
    zh_dict_qml,
)
from .qml import (
    Analysis,
    QmlParseError,
    analyze,
    looks_like_ui_text,
    tokenize,
    wrap_text,
    _decode_string,
)

ROOT = Path(__file__).resolve().parents[2]
UPSTREAM_QML = ROOT / "gui" / "qml"
GENERATED_QML = ROOT / "gui" / "qml-zh"
L10N = ROOT / "l10n"
EXACT_TSV = L10N / "zh_CN.tsv"
PATTERNS_TSV = L10N / "zh_CN.patterns.tsv"
PATTERNS_TEST_TSV = L10N / "patterns_test.tsv"
IGNORE_TXT = L10N / "ignore.txt"
TR_QML = Path(__file__).resolve().parent / "qml" / "Tr.qml"
# The question the update asks when the device has the official Peanuts Native: this fork's own sheet, so no upstream copy.
REPLACE_QML = Path(__file__).resolve().parent / "qml" / "ReplaceSheet.qml"
REPORT_DIR = L10N / "report"


class SyncError(RuntimeError):
    pass


# ---------------------------------------------------------------------------
# Overlay patches.  These are tiny, anchored changes to upstream files.  If an
# upstream release changes the anchor, sync.py stops with a clear error so the
# patch can be reviewed rather than silently dropping the language setting.
# ---------------------------------------------------------------------------

LANGUAGE_SETTING = """            Setting {
                live: false
                pic: "settings"
                title: "Language"
                value: Tr.mode === "zh_CN" ? Tr.t("Chinese (Simplified)") : Tr.mode === "en" ? "English" : Tr.t("System")
                trailing: Segmented {
                    width: 306
                    choices: ["System", "Chinese (Simplified)", "English"]
                    picked: Tr.mode === "zh_CN" ? "Chinese (Simplified)" : Tr.mode === "en" ? "English" : "System"
                    onPick: choice => {
                        const mode = choice === "Chinese (Simplified)" ? "zh_CN" : choice === "English" ? "en" : "system"
                        Tr.mode = mode
                        backend.setPref("lang", mode)
                    }
                }
            }
"""

SETTINGS_THEME_ANCHOR = """            pad: 6
            Setting {
                live: false
                pic: "sun"
                title: "Theme"
"""

SETTINGS_LANGUAGE_ANCHOR = """            pad: 6
""" + LANGUAGE_SETTING + """            Setting {
                live: false
                pic: "sun"
                title: "Theme"
"""

MAIN_INIT_OLD = """    Component.onCompleted: {
        const saved = (backend.prefs.window || "").split(",").map(Number)"""
MAIN_INIT_NEW = """    Component.onCompleted: {
        Tr.mode = ["system", "zh_CN", "en"].indexOf(backend.prefs.lang) >= 0 ? backend.prefs.lang : "system"
        const saved = (backend.prefs.window || "").split(",").map(Number)"""

MAIN_TOAST_OLD = "        function onToast(text) { noteText.text = text; note.opacity = 1; noteTimer.restart() }"
MAIN_TOAST_NEW = "        function onToast(text) { noteText.text = Tr.t(text); note.opacity = 1; noteTimer.restart() }"

# The close-while-busy sheet: its two Texts are JS block bindings, which cannot be
# wrapped in Tr.t as one expression, so each returned string is wrapped instead.
MAIN_REPLACE_OLD = "    ContinueSheet {}\n"
MAIN_REPLACE_NEW = "    ContinueSheet {}\n\n    // ---- The device has the official app: asked once before it is removed ----\n    ReplaceSheet {}\n"
MAIN_LEAVE_OLD = '''            Words {
                width: parent.width
                style: "heading"
                text: {
                    if (window.building || backend.upNext.isRunning)
                        return (window.building ? "A build runs" : "Tasks run") + (window.waiting > 0 ? " and " + (window.waiting === 1 ? "1 task waits" : window.waiting + " tasks wait") : "") + ". Stop and close?"
                    if (backend.library.busy === "copy" || window.busyMoves || window.busySaves)
                        return "Copying files. Stop and close?"
                    if (window.busyKits || window.busyUpdate)
                        return "Downloading files. Stop and close?"
                    if (window.busyStorage)
                        return "Deleting files. Stop and close?"
                    if (window.busyCheck)
                        return "Checking game files. Stop and close?"
                    return "Exporting files. Stop and close?"
                }
            }
            Words {
                width: parent.width
                style: "body"
                color: Look.text2
                text: {
                    if (window.building || backend.upNext.isRunning)
                        return "Finished parts are kept. The next build goes on from there." + (window.waiting > 0 ? " The tasks that wait are still on the list next time." : "")
                    if (backend.library.busy === "copy")
                        return "What is already on the device stays and the next copy goes on from there."
                    if (window.busySaves)
                        return "Wait for the save transfer to finish so the device keeps a complete save."
                    if (window.busyKits || window.busyUpdate)
                        return "The download stops and can be started again next time."
                    if (window.busyStorage)
                        return "Some files may remain on disk until you delete them again."
                    if (window.busyCheck)
                        return "Your game files are only read and stay unchanged."
                    return "The export may be incomplete if you close now."
                }
            }
'''

MAIN_LEAVE_NEW = '''            Words {
                width: parent.width
                style: "heading"
                text: {
                    if (window.building || backend.upNext.isRunning)
                        return Tr.t((window.building ? "A build runs" : "Tasks run") + (window.waiting > 0 ? " and " + (window.waiting === 1 ? "1 task waits" : window.waiting + " tasks wait") : "") + ". Stop and close?")
                    if (backend.library.busy === "copy" || window.busyMoves || window.busySaves)
                        return Tr.t("Copying files. Stop and close?")
                    if (window.busyKits || window.busyUpdate)
                        return Tr.t("Downloading files. Stop and close?")
                    if (window.busyStorage)
                        return Tr.t("Deleting files. Stop and close?")
                    if (window.busyCheck)
                        return Tr.t("Checking game files. Stop and close?")
                    return Tr.t("Exporting files. Stop and close?")
                }
            }
            Words {
                width: parent.width
                style: "body"
                color: Look.text2
                text: {
                    if (window.building || backend.upNext.isRunning)
                        return Tr.t("Finished parts are kept. The next build goes on from there." + (window.waiting > 0 ? " The tasks that wait are still on the list next time." : ""))
                    if (backend.library.busy === "copy")
                        return Tr.t("What is already on the device stays and the next copy goes on from there.")
                    if (window.busySaves)
                        return Tr.t("Wait for the save transfer to finish so the device keeps a complete save.")
                    if (window.busyKits || window.busyUpdate)
                        return Tr.t("The download stops and can be started again next time.")
                    if (window.busyStorage)
                        return Tr.t("Some files may remain on disk until you delete them again.")
                    if (window.busyCheck)
                        return Tr.t("Your game files are only read and stay unchanged.")
                    return Tr.t("The export may be incomplete if you close now.")
                }
            }
'''

BUILD_ADVANCED_OLD = (
    '        const on = [[o.anyVersion, "any update version"], [o.forceNup, "import again"], '
    '[o.noShaders, "skip shaders"], [o.dryRun, "dry run"]].filter(x => x[0]).map(x => x[1])'
)
BUILD_ADVANCED_NEW = (
    '        const on = [[o.anyVersion, "any update version"], [o.forceNup, "import again"], '
    '[o.noShaders, "skip shaders"], [o.dryRun, "dry run"]].filter(x => x[0]).map(x => Tr.t(x[1]))'
)

LIBRARY_NEWER_OLD = '        advice: page.newer.slice(0, 4).map(p => p.name).join(", ")'
LIBRARY_NEWER_NEW = '        advice: page.newer.slice(0, 4).map(p => Tr.t(p.name)).join(", ")'

GAMES_NAMES_OLD = '        const some = games.slice(0, 4).map(g => g.name)'
GAMES_NAMES_NEW = '        const some = games.slice(0, 4).map(g => Tr.t(g.name))'

PATCHES: Dict[str, List[Tuple[str, str, str]]] = {
    "BuildPage.qml": [
        (BUILD_ADVANCED_OLD, BUILD_ADVANCED_NEW, "translate advanced option labels"),
    ],
    "SettingsPage.qml": [
        (SETTINGS_THEME_ANCHOR, SETTINGS_LANGUAGE_ANCHOR, "Language setting row"),
    ],
    "LibraryPage.qml": [
        (LIBRARY_NEWER_OLD, LIBRARY_NEWER_NEW, "translate the game names in the newer build kit notice"),
    ],
    "GamesPage.qml": [
        (GAMES_NAMES_OLD, GAMES_NAMES_NEW, "translate the game names in the build kit update notice"),
    ],
    "Main.qml": [
        (MAIN_INIT_OLD, MAIN_INIT_NEW, "initialize the language mode from prefs.lang"),
        (MAIN_TOAST_OLD, MAIN_TOAST_NEW, "translate toast text"),
        (MAIN_LEAVE_OLD, MAIN_LEAVE_NEW, "translate the leave-while-busy sheet"),
        (MAIN_REPLACE_OLD, MAIN_REPLACE_NEW, "show the question about the official app"),
    ],
}

SKIP_SUFFIXES = {".svg", ".png", ".jpg", ".ico"}

QMLEXTRA = """singleton Tr 1.0 Tr.qml
singleton ZhDict 1.0 ZhDict.qml
"""


@dataclass
class BuildResult:
    files: Dict[str, bytes]
    analyses: Dict[str, Analysis]
    static_keys: Set[str]
    dynamic: Dict[str, List[Tuple[str, str, int, str]]]
    candidates: Dict[str, List[Tuple[str, int]]]


def apply_patches(name: str, text: str) -> str:
    for old, new, why in PATCHES.get(name, []):
        count = text.count(old)
        if count != 1:
            raise SyncError(
                "patch anchor for %s (%s) matched %d times, expected once; "
                "upstream changed - review tools/l10n/sync.py" % (name, why, count)
            )
        text = text.replace(old, new)
    return text


def collect_literal_candidates(text: str) -> Iterable[Tuple[str, int]]:
    """English string literals in a QML file that a translator may need."""
    for i, tok in enumerate(tokenize(text)):
        if tok.kind == "string":
            value = _decode_string(tok.value)
        elif tok.kind == "template":
            raw = tok.value
            if not (raw.startswith("`") and raw.endswith("`")) or "${" in raw:
                continue
            value = raw[1:-1]
        else:
            continue
        if value is None or not looks_like_ui_text(value):
            continue
        if re.search(r"[\u4e00-\u9fff]", value):
            continue
        line = text.count("\n", 0, tok.start) + 1
        yield value, line


def build(catalog: Catalog) -> BuildResult:
    if not UPSTREAM_QML.is_dir():
        raise SyncError("missing upstream QML directory: %s" % UPSTREAM_QML)
    files: Dict[str, bytes] = {}
    analyses: Dict[str, Analysis] = {}
    static: Set[str] = set()
    dynamic: Dict[str, List[Tuple[str, str, int, str]]] = {}
    candidates: Dict[str, List[Tuple[str, int]]] = {}

    for path in sorted(UPSTREAM_QML.rglob("*")):
        if path.is_dir():
            continue
        rel = path.relative_to(UPSTREAM_QML).as_posix()
        raw = path.read_bytes()
        if path.suffix == ".qml":
            try:
                text = raw.decode("utf-8")
            except UnicodeDecodeError as exc:
                raise SyncError("%s is not UTF-8: %s" % (path, exc)) from exc
            text = apply_patches(rel, text)
            local_name = path.name
            analysis = analyze(text)
            analyses[rel] = analysis
            static |= analysis.static_keys
            for edit in analysis.dynamic:
                dynamic.setdefault(rel, []).append(
                    (edit.type_name, edit.prop, edit.line, edit.expression.strip())
                )
            text = wrap_text(analysis)
            files[rel] = text.encode("utf-8")
            # Candidates are reported against the generated text (so strings
            # added by patches are visible too), but analyses above stay keyed
            # to pre-wrap expressions for --add-missing.
            for value, line in collect_literal_candidates(text):
                candidates.setdefault(value, []).append((rel, line))
        else:
            files[rel] = raw

    # The qmldir gets the two singletons declared by this overlay.
    qmldir = UPSTREAM_QML / "qmldir"
    if qmldir.exists():
        existing = files.get("qmldir", b"").decode("utf-8")
    else:
        existing = ""
    if "Tr.qml" not in existing:
        files["qmldir"] = (existing.rstrip("\n") + "\n" + QMLEXTRA).encode("utf-8")
    files["Tr.qml"] = TR_QML.read_text(encoding="utf-8").encode("utf-8")
    files["ZhDict.qml"] = zh_dict_qml(catalog).encode("utf-8")
    files["ReplaceSheet.qml"] = REPLACE_QML.read_text(encoding="utf-8").encode("utf-8")

    # A patched SettingsPage/Main analysis is the source of truth for keys.
    for analysis in analyses.values():
        if analysis.static_keys:
            static |= analysis.static_keys

    return BuildResult(
        files=files,
        analyses=analyses,
        static_keys=static,
        dynamic=dynamic,
        candidates=candidates,
    )


def write_tree(result: BuildResult) -> None:
    if GENERATED_QML.name != "qml-zh" or GENERATED_QML.parent.name != "gui":
        raise SyncError("refusing to write to unexpected directory %s" % GENERATED_QML)
    if GENERATED_QML.exists():
        shutil.rmtree(GENERATED_QML)
    for rel, data in result.files.items():
        dest = GENERATED_QML / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)


def tree_diff(result: BuildResult) -> List[str]:
    problems: List[str] = []
    if not GENERATED_QML.is_dir():
        return ["generated directory %s does not exist" % GENERATED_QML]
    actual: Set[str] = set()
    for path in GENERATED_QML.rglob("*"):
        if path.is_file():
            rel = path.relative_to(GENERATED_QML).as_posix()
            actual.add(rel)
    expected = set(result.files)
    for rel in sorted(expected - actual):
        problems.append("missing: %s" % rel)
    for rel in sorted(actual - expected):
        problems.append("unexpected: %s" % rel)
    for rel in sorted(expected & actual):
        if (GENERATED_QML / rel).read_bytes() != result.files[rel]:
            problems.append("stale: %s" % rel)
    return problems


def missing_static(catalog: Catalog, static: Set[str]) -> List[str]:
    return sorted(
        key
        for key in static
        if re.search(r"[A-Za-z\u4e00-\u9fff]", key)
        and (not catalog.exact.get(key) or not catalog.exact.get(key, "").strip())
    )


def load_ignore() -> Set[str]:
    if not IGNORE_TXT.exists():
        return set()
    ignored: Set[str] = set()
    for raw in IGNORE_TXT.read_text(encoding="utf-8").splitlines():
        if raw.strip() and not raw.lstrip().startswith("#"):
            ignored.add(raw)
    return ignored


def untranslated_candidates(catalog: Catalog, candidates: Dict[str, List[Tuple[str, int]]]) -> List[str]:
    out = []
    ignored = load_ignore()
    for key in sorted(candidates):
        if key in ignored:
            continue
        if key not in catalog.exact or not catalog.exact.get(key, "").strip():
            # A literal that a pattern rule will handle is not a missing exact
            # entry (e.g. a dynamic format fragment shown in a report).
            if any(rule.apply(key) is not None for rule in catalog.rules):
                continue
            out.append(key)
    return out


def run_pattern_tests(catalog: Catalog) -> List[str]:
    failures: List[str] = []
    if not PATTERNS_TEST_TSV.exists():
        return failures
    for lineno, raw in enumerate(PATTERNS_TEST_TSV.read_text(encoding="utf-8").splitlines(), 1):
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        fields = raw.split("\t")
        if len(fields) != 2:
            failures.append("patterns_test.tsv:%d: expected 'English<TAB>expected'" % lineno)
            continue
        english, expected = fields
        got = catalog.translate(english)
        if got != expected:
            failures.append(
                "patterns_test.tsv:%d: %r -> %r, expected %r" % (lineno, english, got, expected)
            )
    return failures


def write_reports(
    catalog: Catalog,
    result: BuildResult,
    missing: Sequence[str],
    candidate_missing: Sequence[str],
    rust_candidates: Optional[Sequence[Tuple[str, int, str]]],
) -> None:
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    (REPORT_DIR / "missing-static.txt").write_text(
        "\n".join(missing) + ("\n" if missing else ""), encoding="utf-8"
    )
    lines: List[str] = []
    for rel in sorted(result.dynamic):
        for type_name, prop, line, expr in result.dynamic[rel]:
            expr_one = re.sub(r"\s+", " ", expr)
            lines.append("%s:%d\t%s.%s\t%s" % (rel, line, type_name, prop, expr_one))
    (REPORT_DIR / "dynamic-expressions.tsv").write_text(
        "\n".join(lines) + ("\n" if lines else ""), encoding="utf-8"
    )
    cand_lines: List[str] = []
    for key in candidate_missing:
        where = result.candidates.get(key, [])
        first = "%s:%d" % where[0] if where else ""
        cand_lines.append("%s\t%s" % (key, first))
    (REPORT_DIR / "untranslated-candidates.txt").write_text(
        "\n".join(cand_lines) + ("\n" if cand_lines else ""), encoding="utf-8"
    )
    if rust_candidates is not None:
        rust_lines = ["%s:%d\t%s" % (rel, line, text) for rel, line, text in rust_candidates]
        (REPORT_DIR / "untranslated-rust.txt").write_text(
            "\n".join(rust_lines) + ("\n" if rust_lines else ""), encoding="utf-8"
        )


def _rust_candidates(catalog: Catalog) -> Optional[List[Tuple[str, int, str]]]:
    """Sentence-like Rust literals that are not already exact entries.

    This is a review list, not a correctness check: many Rust strings are log
    lines or command output that never reach the window.  It is useful when an
    upstream release adds new user-facing messages.
    """
    try:
        from .scan import rust_literals
    except Exception:
        return None
    found: List[Tuple[str, int, str]] = []
    crates = ROOT / "crates"
    if not crates.is_dir():
        return found
    for path in sorted(crates.rglob("*.rs")):
        rel = path.relative_to(ROOT).as_posix()
        # Only Cargo build scripts live outside src/; crates/build/src/build.rs
        # is ordinary library code and holds UI messages (build steps, problems).
        is_cargo_script = path.name == "build.rs" and path.parent.name != "src"
        if "/tests/" in "/" + rel or path.name == "fake.rs" or is_cargo_script:
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except OSError:
            continue
        # Inline unit tests are not UI strings; drop them from the review list.
        marker = text.find("#[cfg(test)]")
        if marker >= 0:
            text = text[:marker]
        for line, value in rust_literals(text):
            if not looks_like_ui_text(value):
                continue
            if value in catalog.exact or any(rule.apply(value) for rule in catalog.rules):
                continue
            if len(value) < 6 or " " not in value and not value[0].isupper():
                continue
            found.append((rel, line, value))
    return found


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="don't write; fail if gui/qml-zh is stale")
    parser.add_argument("--strict", action="store_true", help="fail when a QML UI key has no translation")
    parser.add_argument("--add-missing", action="store_true", help="append untranslated QML keys to l10n/zh_CN.tsv")
    parser.add_argument("--report", action="store_true", help="write reports under l10n/report/")
    args = parser.parse_args(argv)

    if args.check and args.add_missing:
        print("error: --check and --add-missing cannot be combined", file=sys.stderr)
        return 2
    if not TR_QML.exists():
        print("error: missing %s" % TR_QML, file=sys.stderr)
        return 2

    try:
        catalog = load_catalog(EXACT_TSV, PATTERNS_TSV)
    except CatalogError as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2

    try:
        result = build(catalog)
    except (SyncError, QmlParseError) as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2

    test_failures = run_pattern_tests(catalog)
    missing = missing_static(catalog, result.static_keys)
    candidate_missing = untranslated_candidates(catalog, result.candidates)

    if args.add_missing and missing:
        additions = dict(catalog.exact)
        for key in missing:
            additions[key] = ""
        write_exact(EXACT_TSV, additions)
        catalog = load_catalog(EXACT_TSV, PATTERNS_TSV)
        result = build(catalog)
        missing = missing_static(catalog, result.static_keys)
        candidate_missing = untranslated_candidates(catalog, result.candidates)

    if args.check:
        problems = tree_diff(result)
        if problems:
            print("gui/qml-zh is out of date (" + str(len(problems)) + " file(s)):")
            for problem in problems[:30]:
                print("  " + problem)
            return 1
        print("gui/qml-zh is up to date.")
    else:
        try:
            write_tree(result)
        except SyncError as exc:
            print("error: %s" % exc, file=sys.stderr)
            return 2
        print("Generated gui/qml-zh (%d files)." % len(result.files))

    print(
        "Exact entries: %d; pattern rules: %d; QML expression sites: %d; "
        "missing QML keys: %d; untranslated literal candidates: %d"
        % (
            len(catalog.exact),
            len(catalog.rules),
            sum(len(a.edits) for a in result.analyses.values()),
            len(missing),
            len(candidate_missing),
        )
    )
    if missing:
        print("Missing QML keys (first 30):")
        for key in missing[:30]:
            print("  %s" % key)
    if test_failures:
        print("Pattern tests failed:")
        for failure in test_failures:
            print("  " + failure)
        return 1

    rust = _rust_candidates(catalog) if args.report else None
    if args.report:
        write_reports(catalog, result, missing, candidate_missing, rust)
        print("Reports written to %s" % REPORT_DIR)

    if args.strict and missing:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
