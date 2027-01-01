#!/usr/bin/env python3
"""Cross-platform idempotent installer for assets (semver-aware)."""

from __future__ import annotations

import argparse
import os
import re
import shutil
import sys
import tarfile
import tempfile
from pathlib import Path

REQUIRED_FONTS = ("fonts/font.ttf", "fonts/mono.ttf", "fonts/cjk.ttf", "fonts/icons.ttf")
ASSET_DIRS = ("fonts", "skins", "tables", "defaults", "brand")


def parse_semver(ver: str) -> tuple[int, int, int]:
    v = ver.strip().lstrip("vV").split("-", 1)[0].split("+", 1)[0]
    parts = v.split(".")
    nums = [0, 0, 0]
    for i in range(min(3, len(parts))):
        try:
            nums[i] = int(parts[i])
        except ValueError:
            nums[i] = 0
    return (nums[0], nums[1], nums[2])


def read_manifest_ver(mf: Path) -> str:
    if not mf.is_file():
        return ""
    txt = mf.read_text(encoding="utf-8")
    vm = re.search(r'^version:\s*(?:!ver\s+)?\"?([^\"\s]+)\"?', txt, re.M)
    return vm.group(1) if vm else ""


def default_assets_dir(all_users: bool) -> Path:
    env = os.environ.get("XU_ASSETS_DIR", "").strip()
    if env:
        return Path(env).expanduser()
    if sys.platform == "darwin":
        if all_users:
            return Path("/Library/Application Support/Xu/assets")
        return Path.home() / "Library/Application Support/Xu/assets"
    if os.name == "nt":
        if all_users:
            return Path(os.environ.get("ProgramData", r"C:\ProgramData")) / "Xu/assets"
        return Path(os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData/Local"))) / "Xu/assets"
    if all_users:
        return Path("/usr/share/xu/assets")
    xdg = os.environ.get("XDG_DATA_HOME", "").strip()
    base = Path(xdg) if xdg else Path.home() / ".local/share"
    return base / "xu/assets"


def default_config_dir() -> Path:
    env_cfg = os.environ.get("XU_SYSTEM_CONFIG", "").strip()
    if env_cfg:
        return Path(env_cfg).expanduser().parent
    if os.name == "nt":
        return Path(os.environ.get("APPDATA", str(Path.home() / "AppData/Roaming"))) / "Xu"
    xdg = os.environ.get("XDG_CONFIG_HOME", "").strip()
    base = Path(xdg) if xdg else Path.home() / ".config"
    return base / "xu"


def default_config_path() -> Path:
    env_cfg = os.environ.get("XU_SYSTEM_CONFIG", "").strip()
    if env_cfg:
        return Path(env_cfg).expanduser()
    return default_config_dir() / "system.xun"


def is_satisfied(dest: Path, want_ver: str) -> bool:
    inst_ver = read_manifest_ver(dest / "manifest.xun")
    if not inst_ver:
        return False
    if parse_semver(inst_ver) < parse_semver(want_ver):
        return False
    for rel in REQUIRED_FONTS:
        fp = dest / rel
        if not fp.is_file() or fp.stat().st_size <= 64:
            return False
    return True


def seed_config(dest: Path) -> None:
    cfg_path = default_config_path()
    cfg_dir = cfg_path.parent
    cfg_dir.mkdir(parents=True, exist_ok=True)
    src_sys = dest / "defaults/system.xun"
    if src_sys.is_file() and not cfg_path.is_file():
        shutil.copy2(src_sys, cfg_path)
        print(f"Seeded unified system config: {cfg_path}")
    wc_path = cfg_dir / "window_controls.conf"
    src_wc = dest / "defaults/window_controls.conf"
    if src_wc.is_file() and not wc_path.is_file():
        shutil.copy2(src_wc, wc_path)
        print(f"Seeded legacy window controls: {wc_path}")
    store_path = cfg_dir / "store.xun"
    src_store = dest / "defaults/store.xun"
    if src_store.is_file() and not store_path.is_file():
        shutil.copy2(src_store, store_path)
        print(f"Seeded store config: {store_path}")


def stage_from_source(src: Path, stage: Path) -> None:
    if src.is_file():
        with tarfile.open(src, "r:*") as tf:
            for member in tf.getmembers():
                rel = Path(member.name)
                if rel.is_absolute() or ".." in rel.parts:
                    raise SystemExit(f"ERROR: unsafe tar member: {member.name}")
                tf.extract(member, stage, filter="data")
        return
    shutil.copy2(src / "manifest.xun", stage / "manifest.xun")
    for dname in ASSET_DIRS:
        sd = src / dname
        if sd.is_dir():
            shutil.copytree(sd, stage / dname)


def atomic_replace(stage: Path, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    backup = dest.parent / f".assets-bak-{os.getpid()}"
    if backup.exists():
        shutil.rmtree(backup)
    had_dest = dest.exists()
    if had_dest:
        dest.rename(backup)
    try:
        stage.rename(dest)
    except Exception:
        if had_dest and backup.exists() and not dest.exists():
            backup.rename(dest)
        raise
    if backup.exists():
        shutil.rmtree(backup)


def install_binary(root: Path, all_users: bool) -> None:
    bin_name = "assets.exe" if os.name == "nt" else "assets"
    built = root / "build" / bin_name
    if not built.is_file():
        return
    if os.name == "nt":
        if all_users:
            target_dir = Path(os.environ.get("ProgramData", r"C:\ProgramData")) / "Xu/bin"
        else:
            target_dir = Path(os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData/Local"))) / "Xu/bin"
    elif all_users:
        target_dir = Path("/usr/local/bin")
    else:
        target_dir = Path.home() / ".local/bin"
    try:
        target_dir.mkdir(parents=True, exist_ok=True)
        dst = target_dir / bin_name
        tmp = target_dir / f".{bin_name}.tmp"
        shutil.copy2(built, tmp)
        if os.name != "nt":
            tmp.chmod(0o755)
        tmp.replace(dst)
    except PermissionError as exc:
        hint = " (omit --all-users for a non-admin per-user install in %LOCALAPPDATA%\\Xu)" if all_users else ""
        raise SystemExit(f"ERROR: permission denied writing binary to {target_dir}: {exc}{hint}") from exc
    if os.name != "nt":
        compat_bin = target_dir / "xu-assets"
        try:
            if compat_bin.is_symlink() or not compat_bin.exists():
                if compat_bin.is_symlink():
                    compat_bin.unlink()
                compat_bin.symlink_to(dst.name)
        except OSError:
            pass
    print(f"Installed binary: {dst}")


def ensure_compat_assets_symlink(dest: Path) -> None:
    if os.name == "nt" or dest.name != "assets":
        return
    compat_dir = dest.parent / "xu-assets"
    try:
        if compat_dir.is_symlink():
            compat_dir.unlink()
        if not compat_dir.exists():
            compat_dir.symlink_to(dest.name)
    except OSError:
        pass


def main() -> int:
    root = Path(__file__).resolve().parent.parent
    ap = argparse.ArgumentParser()
    ap.add_argument("--prefix", default="")
    ap.add_argument("--source", default=str(root))
    ap.add_argument("--all-users", action="store_true")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--no-bin", action="store_true")
    args = ap.parse_args()

    src = Path(args.source).expanduser().resolve()
    dest = Path(args.prefix).expanduser().resolve() if args.prefix else default_assets_dir(args.all_users)

    if src.is_dir():
        want_ver = read_manifest_ver(src / "manifest.xun")
        if not want_ver:
            raise SystemExit(f"ERROR: missing manifest.xun in {src}")
    else:
        with tarfile.open(src, "r:*") as tf:
            mf_data = tf.extractfile("manifest.xun")
            if mf_data is None:
                raise SystemExit(f"ERROR: missing manifest.xun in {src}")
            txt = mf_data.read().decode("utf-8")
            vm = re.search(r'^version:\s*(?:!ver\s+)?\"?([^\"\s]+)\"?', txt, re.M)
            want_ver = vm.group(1) if vm else ""

    if not args.force and is_satisfied(dest, want_ver):
        print(f"assets v{want_ver} already installed at {dest} (skip)")
        if not args.check:
            ensure_compat_assets_symlink(dest)
            seed_config(dest)
            if not args.no_bin:
                install_binary(root, args.all_users)
        return 0

    if args.check:
        print(f"assets v{want_ver} needs install/upgrade at {dest}")
        return 1

    try:
        dest.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix=".assets-stage-", dir=str(dest.parent)) as tmp:
            stage = Path(tmp) / "assets"
            stage.mkdir(parents=True, exist_ok=True)
            stage_from_source(src, stage)
            atomic_replace(stage, dest)
    except PermissionError as exc:
        hint = (
            " (--all-users requires an Administrator terminal on Windows; "
            "omit --all-users to install per-user without admin rights)"
            if args.all_users
            else " (choose a writable --prefix or run with appropriate permissions)"
        )
        raise SystemExit(f"ERROR: permission denied installing assets to {dest}: {exc}{hint}") from exc

    print(f"Installed assets v{want_ver} to {dest}")
    ensure_compat_assets_symlink(dest)
    seed_config(dest)
    if not args.no_bin:
        install_binary(root, args.all_users)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
