#!/usr/bin/env python3
"""Enforce layering DAG, <800 lines per .xu file, and zero #xuos imports in assets."""

from __future__ import annotations

import re
import sys
from pathlib import Path

RANK = {"core": 0, "platform": 1, "app": 2, "root": 3}
MAX_LINES = 800
IMPORT_RE = re.compile(r'^\s*(?:[a-zA-Z_][a-zA-Z0-9_]*\s+)?#([^\s"\']+)', re.M)


def pkg_of(rel: Path) -> str:
    if len(rel.parts) == 1:
        return "root"
    return rel.parts[0]


def main() -> int:
    root = Path(__file__).resolve().parent.parent
    errors: list[str] = []
    for p in sorted(root.rglob("*.xu")):
        rel = p.relative_to(root)
        if rel.parts[0] in ("build", "dist", ".git"):
            continue
        text = p.read_text(encoding="utf-8")
        lines = text.splitlines()
        if len(lines) >= MAX_LINES:
            errors.append(f"LINE LIMIT: {rel} has {len(lines)} lines (must be < {MAX_LINES})")
        if "../xuos" in text:
            errors.append(f"COUPLING: {rel} references ../xuos")
        src_pkg = pkg_of(rel)
        src_rank = RANK.get(src_pkg, 3)
        for m in IMPORT_RE.finditer(text):
            imp = m.group(1)
            if imp.startswith("xuos/") or imp == "xuos":
                errors.append(f"COUPLING: {rel} imports #{imp}")
            if imp.startswith("assets/"):
                dst_pkg = imp.split("/", 1)[1].split("/", 1)[0]
                dst_rank = RANK.get(dst_pkg, 99)
                if dst_rank >= src_rank and src_pkg != dst_pkg:
                    errors.append(f"LAYER: {rel} ({src_pkg}:{src_rank}) -> {imp} ({dst_pkg}:{dst_rank})")
    if errors:
        for e in errors:
            print(e, file=sys.stderr)
        return 1
    print("OK: assets layering & line limits verified")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
