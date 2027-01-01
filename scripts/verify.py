#!/usr/bin/env python3
"""Verify assets files against manifest.xun SHA-256 and byte sizes."""

from __future__ import annotations

import argparse
import hashlib
import re
from pathlib import Path


def parse_manifest(path: Path) -> tuple[str, list[dict[str, object]]]:
    txt = path.read_text(encoding="utf-8")
    vm = re.search(r"^version:\s*(?:!ver\s+)?\"?([^\"\s]+)\"?", txt, re.M)
    ver = vm.group(1) if vm else "unknown"
    entries: list[dict[str, object]] = []
    cur: dict[str, object] | None = None
    for raw in txt.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        m_path = re.match(r'^-\s+path:\s*"?([^"]+)"?$', line)
        if m_path:
            if cur:
                entries.append(cur)
            cur = {"path": m_path.group(1)}
            continue
        if cur is not None:
            m_sha = re.match(r'^sha256:\s*"?([0-9a-fA-F]{64})"?$', line)
            if m_sha:
                cur["sha256"] = m_sha.group(1).lower()
                continue
            m_sz = re.match(r"^size:\s*(\d+)$", line)
            if m_sz:
                cur["size"] = int(m_sz.group(1))
                continue
    if cur:
        entries.append(cur)
    return ver, entries


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=str(Path(__file__).resolve().parent.parent))
    args = ap.parse_args()
    root = Path(args.root).resolve()
    mf = root / "manifest.xun"
    if not mf.is_file():
        print(f"ERROR: missing manifest: {mf}")
        return 1
    ver, entries = parse_manifest(mf)
    if not entries:
        print(f"ERROR: manifest has zero entries: {mf}")
        return 1
    errors = 0
    for ent in entries:
        rel = str(ent.get("path", ""))
        fp = root / rel
        if not fp.is_file():
            print(f"FAIL missing: {rel}")
            errors += 1
            continue
        actual_sz = fp.stat().st_size
        want_sz = ent.get("size")
        if isinstance(want_sz, int) and actual_sz != want_sz:
            print(f"FAIL size: {rel} (got {actual_sz}, want {want_sz})")
            errors += 1
            continue
        want_sha = str(ent.get("sha256", ""))
        actual_sha = sha256_file(fp)
        if want_sha and actual_sha != want_sha:
            print(f"FAIL sha256: {rel} (got {actual_sha}, want {want_sha})")
            errors += 1
    if errors:
        print(f"FAIL: {errors} error(s) in assets v{ver}")
        return 1
    print(f"OK: assets v{ver} ({len(entries)}/{len(entries)} files verified at {root})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
