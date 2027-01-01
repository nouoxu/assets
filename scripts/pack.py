#!/usr/bin/env python3
"""Build deterministic assets release archives and SHA256SUMS."""

from __future__ import annotations

import gzip
import hashlib
import io
import os
import re
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path

ASSET_DIRS = ("fonts", "skins", "tables", "defaults", "brand")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def collect_paths(root: Path) -> list[Path]:
    paths: list[Path] = [root / "manifest.xun"]
    for dname in ASSET_DIRS:
        base = root / dname
        if not base.is_dir():
            continue
        for dirpath, dirnames, filenames in os.walk(base):
            dirnames.sort()
            for fname in sorted(filenames):
                if fname.startswith(".") or fname.endswith(".tmp"):
                    continue
                paths.append(Path(dirpath) / fname)
    paths.sort(key=lambda p: p.relative_to(root).as_posix())
    return paths


def build_deterministic_tar(root: Path, paths: list[Path]) -> bytes:
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w", format=tarfile.USTAR_FORMAT) as tf:
        for fp in paths:
            rel = fp.relative_to(root).as_posix()
            data = fp.read_bytes()
            ti = tarfile.TarInfo(name=rel)
            ti.size = len(data)
            ti.mode = 0o644
            ti.uid = 0
            ti.gid = 0
            ti.uname = ""
            ti.gname = ""
            ti.mtime = 0
            tf.addfile(ti, io.BytesIO(data))
    return buf.getvalue()


def main() -> int:
    root = Path(__file__).resolve().parent.parent
    subprocess.run([sys.executable, str(root / "scripts/gen_manifest.py"), str(root)], check=True)
    subprocess.run([sys.executable, str(root / "scripts/verify.py"), "--root", str(root)], check=True)

    txt = (root / "xu.xun").read_text(encoding="utf-8")
    vm = re.search(r"^version:\s*!ver\s+(\S+)", txt, re.M)
    if not vm:
        raise SystemExit("ERROR: missing version in xu.xun")
    version = vm.group(1)

    dist = root / "dist"
    dist.mkdir(parents=True, exist_ok=True)
    paths = collect_paths(root)
    tar_bytes = build_deterministic_tar(root, paths)

    tgz_name = f"assets-{version}.tar.gz"
    tgz_path = dist / tgz_name
    with tgz_path.open("wb") as raw_f:
        with gzip.GzipFile(filename="", mode="wb", fileobj=raw_f, mtime=0) as gz:
            gz.write(tar_bytes)

    artifacts = [tgz_path]
    zstd_bin = shutil.which("zstd")
    if zstd_bin:
        tar_tmp = dist / f"assets-{version}.tar"
        zst_path = dist / f"assets-{version}.tar.zst"
        tar_tmp.write_bytes(tar_bytes)
        try:
            subprocess.run([zstd_bin, "-q", "-f", "-9", str(tar_tmp), "-o", str(zst_path)], check=True)
            artifacts.append(zst_path)
        finally:
            tar_tmp.unlink(missing_ok=True)

    sums_lines = [f"{sha256_file(p)}  {p.name}" for p in artifacts]
    sums_path = dist / "SHA256SUMS"
    sums_path.write_text("\n".join(sums_lines) + "\n", encoding="utf-8", newline="\n")

    for p in artifacts:
        print(f"Packed {p} ({p.stat().st_size} bytes)")
    print(f"Wrote {sums_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
