#!/usr/bin/env python3
"""Generate deterministic manifest.xun for assets."""

from __future__ import annotations

import hashlib
import os
import re
import sys
from pathlib import Path

ASSET_DIRS = ("fonts", "skins", "tables", "defaults", "brand")
ASSET_ID = "org.xulang.assets"
ASSET_NAME = "Xu Shared Assets"
SCHEMA_VERSION = 1


def read_xu_versions(root: Path) -> tuple[str, str]:
    txt = (root / "xu.xun").read_text(encoding="utf-8")
    vm = re.search(r"^version:\s*!ver\s+(\S+)", txt, re.M)
    xm = re.search(r"^xu:\s*!ver\s+(\S+)", txt, re.M)
    if not vm:
        raise SystemExit("ERROR: missing version: !ver ... in xu.xun")
    return vm.group(1), xm.group(1) if xm else "0.21.12"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def collect_files(root: Path) -> list[dict[str, object]]:
    items: list[dict[str, object]] = []
    for dname in ASSET_DIRS:
        base = root / dname
        if not base.is_dir():
            continue
        for dirpath, dirnames, filenames in os.walk(base):
            dirnames.sort()
            for fname in sorted(filenames):
                if fname.startswith(".") or fname.endswith(".tmp"):
                    continue
                fp = Path(dirpath) / fname
                rel = fp.relative_to(root).as_posix()
                st = fp.stat()
                items.append(
                    {
                        "path": rel,
                        "sha256": sha256_file(fp),
                        "size": int(st.st_size),
                    }
                )
    items.sort(key=lambda x: str(x["path"]))
    return items


def format_manifest(version: str, min_xu: str, items: list[dict[str, object]]) -> str:
    total = sum(int(i["size"]) for i in items)
    lines = [
        f"id: {ASSET_ID}",
        f"name: {ASSET_NAME}",
        f"version: !ver {version}",
        f"schema_version: {SCHEMA_VERSION}",
        f"min_xu_version: {min_xu}",
        f"file_count: {len(items)}",
        f"total_bytes: {total}",
        "files:",
    ]
    for it in items:
        lines.append(f"  - path: \"{it['path']}\"")
        lines.append(f"    sha256: \"{it['sha256']}\"")
        lines.append(f"    size: {it['size']}")
    return "\n".join(lines) + "\n"


def main() -> int:
    root = Path(__file__).resolve().parent.parent
    if len(sys.argv) > 1:
        root = Path(sys.argv[1]).resolve()
    version, min_xu = read_xu_versions(root)
    items = collect_files(root)
    if not items:
        print("ERROR: no asset files found", file=sys.stderr)
        return 1
    out = format_manifest(version, min_xu, items)
    mf = root / "manifest.xun"
    mf.write_text(out, encoding="utf-8", newline="\n")
    total = sum(int(i["size"]) for i in items)
    print(f"Generated {mf} (v{version}, {len(items)} files, {total} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
