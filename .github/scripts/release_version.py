# Developed by @davdxpx
"""The version of the next builder release (docs/specs/versioning.md).

Usage: release_version.py VERSION_FILE < tags (one existing release tag per line)

The fourth component is a local hotfix on top of an upstream version (for example 1.4.6.1); it counts as its own
release, and the next local hotfix increments it to 1.4.6.2. A three-component VERSION keeps upstream's rule and
moves to the next patch (1.4.6 -> 1.4.7) even when hotfix tags exist.
"""
from __future__ import annotations

import re
import sys

RE_TAG = re.compile(r"^v(\d+)\.(\d+)\.(\d+)(?:\.(\d+))?$")


def next_version(committed: str, tags: list[str]) -> str:
    """committed if v<committed> is not released yet, else the next patch, or the next hotfix for a four-part version."""
    m = RE_TAG.match("v" + committed.strip())
    if not m:
        raise ValueError(f"VERSION is not MAJOR.MINOR.PATCH[.HOTFIX]: {committed!r}")
    version = tuple(int(v) if v is not None else None for v in m.groups())
    released = [
        tuple(int(v) if v is not None else None for v in t.groups())
        for t in (RE_TAG.match(tag.strip()) for tag in tags)
        if t
    ]
    base = version[:3]
    if version[3] is not None:
        if version not in released:
            return committed.strip()
        hotfixes = [v[3] for v in released if v[:3] == base and v[3] is not None]
        return ".".join(map(str, (*base, max(hotfixes) + 1)))
    released_plain = {v[:3] for v in released if v[3] is None}
    if base not in released_plain:
        return committed.strip()
    major, minor, _ = base
    patch = max(p for (a, b, p) in released_plain if (a, b) == (major, minor))
    return f"{major}.{minor}.{patch + 1}"


if __name__ == "__main__":
    with open(sys.argv[1], encoding="utf-8") as f:
        print(next_version(f.read(), sys.stdin.read().split()))
