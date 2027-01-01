#!/usr/bin/env python3
"""Package Xu App Store (with bundled shared assets) for all platforms."""
from __future__ import annotations

import argparse
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import platform
import re
import shutil
import struct
import subprocess
import tarfile
import tempfile
import zipfile

LINUX_ARCH_MAP = {
    "linux-x64": ("amd64", "x86_64"),
    "linux-arm64": ("arm64", "aarch64"),
    "linux-riscv64": ("riscv64", "riscv64"),
    "linux-loongarch64": ("loong64", "loongarch64"),
}

ROOT = Path(__file__).resolve().parents[1]
ASSET_DIRS = ("fonts", "skins", "tables", "defaults", "brand")

TARGET_BINS = {
    "macos-arm64": ("assets", "build/assets-macos-arm64"),
    "macos-x64": ("assets", "build/assets-macos-x64"),
    "linux-x64": ("assets", "build/assets-linux-x64"),
    "linux-arm64": ("assets", "build/assets-linux-arm64"),
    "linux-riscv64": ("assets", "build/assets-linux-riscv64"),
    "linux-loongarch64": ("assets", "build/assets-linux-loongarch64"),
    "windows-x64": ("assets.exe", "build/assets-windows-x64.exe"),
    "windows-arm64": ("assets.exe", "build/assets-windows-arm64.exe"),
    "xuos-x64": ("assets.xex", "build/assets.xex"),
    "xuos-arm64": ("assets-arm64.xex", "build/assets-arm64.xex"),
}

TARGET_LABELS = {
    "macos-arm64": "macOS Apple Silicon (arm64)",
    "macos-x64": "macOS Intel (x86_64)",
    "linux-x64": "Linux x86_64",
    "linux-arm64": "Linux AArch64 (arm64)",
    "linux-riscv64": "Linux RISC-V 64 (riscv64)",
    "linux-loongarch64": "Linux LoongArch64 (loongarch64)",
    "windows-x64": "Windows x86_64",
    "windows-arm64": "Windows ARM64",
    "xuos-x64": "XUOS x86_64 (XEX)",
    "xuos-arm64": "XUOS ARM64 (XEX)",
}

ICO_SIZES = (16, 24, 32, 48, 64, 128, 256)
ICNS_PNG_TYPES = (
    (16, b"icp4"),
    (32, b"icp5"),
    (64, b"icp6"),
    (128, b"ic07"),
    (256, b"ic08"),
    (512, b"ic09"),
    (1024, b"ic10"),
)


def read_version() -> str:
    text = (ROOT / "xu.xun").read_text(encoding="utf-8")
    m = re.search(r"^version:\s*!ver\s+([^\s]+)$", text, re.MULTILINE)
    if not m:
        raise SystemExit("Unable to read version from xu.xun")
    return m.group(1)


def read_xu_version() -> str:
    text = (ROOT / "xu.xun").read_text(encoding="utf-8")
    m = re.search(r"^xu:\s*!ver\s+([^\s]+)$", text, re.MULTILINE)
    return m.group(1) if m else "0.21.12"


def find_xu_compiler() -> str:
    env_xu = os.environ.get("XU")
    if env_xu and Path(env_xu).is_file():
        return env_xu
    for cand in (ROOT.parent.parent / "ripetap/xu/bin", ROOT.parent / "xu/bin"):
        exe = cand / ("xu.exe" if platform.system() == "Windows" else "xu")
        if exe.is_file():
            return str(exe)
    w = shutil.which("xu")
    if w:
        return w
    raise SystemExit("Xu compiler not found; set XU or add xu to PATH")


def xu_build_env() -> dict[str, str]:
    env = os.environ.copy()
    for cand in (ROOT.parent.parent / "ripetap/xu", ROOT.parent / "xu"):
        if cand.is_dir() and "XU_ROOT" not in env:
            env["XU_ROOT"] = str(cand)
            env["XU_STDLIB_ROOT"] = str(cand / "src")
            env["XUPATH"] = str(cand / "src")
            break
    return env


def copy_shared_resources(dest_root: Path) -> None:
    """ALWAYS bundle shared resources directly inside the Xu App Store."""
    mf = ROOT / "manifest.xun"
    if not mf.is_file():
        raise SystemExit("Missing manifest.xun — run scripts/gen_manifest.py first")
    dest_root.mkdir(parents=True, exist_ok=True)
    shutil.copy2(mf, dest_root / "manifest.xun")
    for dname in ASSET_DIRS:
        src = ROOT / dname
        if not src.is_dir():
            raise SystemExit(f"Missing shared resource directory: {src}")
        dst = dest_root / dname
        if dst.exists():
            shutil.rmtree(dst)
        shutil.copytree(src, dst)


def file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while chunk := f.read(1024 * 1024):
            h.update(chunk)
    return h.hexdigest()


def write_sha256_entry(sums_file: Path, artifact: Path) -> None:
    digest = file_sha256(artifact)
    entries: dict[str, str] = {}
    if sums_file.is_file():
        for line in sums_file.read_text(encoding="utf-8").splitlines():
            parts = line.strip().split(None, 1)
            if len(parts) == 2:
                entries[parts[1].lstrip("*")] = parts[0]
    entries[artifact.name] = digest
    sums_file.write_text("\n".join(f"{entries[k]}  {k}" for k in sorted(entries)) + "\n", encoding="utf-8")


def set_pe_gui_subsystem(exe_path: Path) -> None:
    buf = bytearray(exe_path.read_bytes())
    if len(buf) < 0x40 or buf[:2] != b"MZ":
        raise SystemExit(f"Not a valid PE/MZ executable: {exe_path}")
    pe_off = int.from_bytes(buf[0x3C:0x40], "little")
    opt_off = pe_off + 24
    if pe_off + 24 + 70 > len(buf) or buf[pe_off:pe_off + 4] != b"PE\x00\x00":
        raise SystemExit(f"Invalid PE header in {exe_path}")
    buf[opt_off + 64:opt_off + 68] = b"\x00\x00\x00\x00"
    buf[opt_off + 68:opt_off + 70] = (2).to_bytes(2, "little")
    exe_path.write_bytes(bytes(buf))


def ensure_macos_icon(dest_icns: Path) -> bool:
    svg = ROOT / "site/assets/assets_mark.svg"
    rsvg = shutil.which("rsvg-convert")
    if rsvg and svg.is_file():
        chunks = bytearray()
        with tempfile.TemporaryDirectory(prefix="assets-icns-") as tmp:
            for size, ostype in ICNS_PNG_TYPES:
                p = Path(tmp) / f"icon_{size}.png"
                subprocess.run([rsvg, "-w", str(size), "-h", str(size), str(svg), "-o", str(p)], check=True)
                data = p.read_bytes()
                chunks += ostype + struct.pack(">I", 8 + len(data)) + data
        dest_icns.parent.mkdir(parents=True, exist_ok=True)
        dest_icns.write_bytes(b"icns" + struct.pack(">I", 8 + len(chunks)) + bytes(chunks))
        return True
    fallback = ROOT / "assets/Assets.icns"
    if fallback.is_file():
        dest_icns.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(fallback, dest_icns)
        return True
    return False


def ensure_windows_icon(dest_ico: Path) -> bool:
    svg = ROOT / "site/assets/assets_mark.svg"
    rsvg = shutil.which("rsvg-convert")
    if rsvg and svg.is_file():
        images: list[tuple[int, bytes]] = []
        with tempfile.TemporaryDirectory(prefix="assets-ico-") as tmp:
            for size in ICO_SIZES:
                p = Path(tmp) / f"icon_{size}.png"
                subprocess.run([rsvg, "-w", str(size), "-h", str(size), str(svg), "-o", str(p)], check=True)
                images.append((size, p.read_bytes()))
        header = struct.pack("<HHH", 0, 1, len(images))
        entries = bytearray()
        payload = bytearray()
        offset = 6 + 16 * len(images)
        for size, data in images:
            dim = 0 if size >= 256 else size
            entries += struct.pack("<BBBBHHII", dim, dim, 0, 0, 1, 32, len(data), offset)
            payload += data
            offset += len(data)
        dest_ico.parent.mkdir(parents=True, exist_ok=True)
        dest_ico.write_bytes(header + bytes(entries) + bytes(payload))
        return True
    fallback = ROOT / "assets/Assets.ico"
    if fallback.is_file():
        dest_ico.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(fallback, dest_ico)
        return True
    return False


WINDOWS_INSTALL_PS1 = r"""$ErrorActionPreference = "Stop"
$SrcDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$InstallDir = Join-Path $env:LOCALAPPDATA "Xu\assets"
$CfgDir = Join-Path $env:APPDATA "Xu"
$StoreExe = Join-Path $InstallDir "assets.exe"
$IconPath = Join-Path $InstallDir "Assets.ico"

# Zero-admin per-user install (no elevation required)
New-Item -ItemType Directory -Force -Path $InstallDir | Out-Null
New-Item -ItemType Directory -Force -Path $CfgDir | Out-Null
Get-ChildItem -LiteralPath $SrcDir -Force | Where-Object {
    $_.Name -notin @("install-windows.ps1", "uninstall-windows.ps1")
} | ForEach-Object {
    Copy-Item -LiteralPath $_.FullName -Destination $InstallDir -Recurse -Force
}

foreach ($Pair in @(@("system.xun", "defaults\system.xun"), @("window_controls.conf", "defaults\window_controls.conf"), @("store.xun", "defaults\store.xun"))) {
    $DstCfg = Join-Path $CfgDir $Pair[0]
    $SrcCfg = Join-Path $InstallDir $Pair[1]
    if ((Test-Path $SrcCfg) -and (-not (Test-Path $DstCfg))) {
        Copy-Item -LiteralPath $SrcCfg -Destination $DstCfg
    }
}

$WshShell = New-Object -ComObject WScript.Shell
$StartMenuDir = Join-Path ([Environment]::GetFolderPath("Programs")) "Xu App Store"
New-Item -ItemType Directory -Force -Path $StartMenuDir | Out-Null
$StartLnk = $WshShell.CreateShortcut((Join-Path $StartMenuDir "Xu App Store.lnk"))
$StartLnk.TargetPath = $StoreExe
$StartLnk.WorkingDirectory = $InstallDir
if (Test-Path $IconPath) { $StartLnk.IconLocation = "$IconPath,0" }
$StartLnk.Save()

$UserPath = [Environment]::GetEnvironmentVariable("Path", "User")
$Parts = @()
if ($UserPath) { $Parts = $UserPath -split ";" | Where-Object { $_ -ne "" } }
if ($Parts -notcontains $InstallDir) {
    [Environment]::SetEnvironmentVariable("Path", (($Parts + $InstallDir) -join ";"), "User")
}
Write-Host "Installed Xu App Store (with shared resources) to $InstallDir"
"""

WINDOWS_UNINSTALL_PS1 = r"""$ErrorActionPreference = "SilentlyContinue"
$InstallDir = Join-Path $env:LOCALAPPDATA "Xu\assets"
Remove-Item -LiteralPath (Join-Path ([Environment]::GetFolderPath("Programs")) "Xu App Store") -Recurse -Force
$UserPath = [Environment]::GetEnvironmentVariable("Path", "User")
if ($UserPath) {
    $Parts = $UserPath -split ";" | Where-Object { $_ -ne "" -and $_.TrimEnd("\") -ne $InstallDir.TrimEnd("\") }
    [Environment]::SetEnvironmentVariable("Path", ($Parts -join ";"), "User")
}
if (Test-Path $InstallDir) { Remove-Item -LiteralPath $InstallDir -Recurse -Force }
Write-Host "Uninstalled Xu App Store from $InstallDir"
"""


def build_macos_app(
    out_dir: Path,
    target: str,
    version: str,
    bin_path: Path,
    make_archive: bool,
    install_app_path: Path | None = None,
) -> Path:
    app_dir = out_dir / "Assets.app"
    if app_dir.exists():
        shutil.rmtree(app_dir)
    contents = app_dir / "Contents"
    macos_dir = contents / "MacOS"
    res_dir = contents / "Resources"
    macos_dir.mkdir(parents=True, exist_ok=True)
    res_dir.mkdir(parents=True, exist_ok=True)

    dst_cli = macos_dir / "assets"
    shutil.copy2(bin_path, dst_cli)
    dst_cli.chmod(0o755)

    # Bundle all shared resources inside Assets.app/Contents/Resources/
    copy_shared_resources(res_dir)
    icon_entry = ""
    if ensure_macos_icon(res_dir / "Assets.icns"):
        icon_entry = "    <key>CFBundleIconFile</key>\n    <string>Assets</string>\n"

    plist = f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>CFBundleDevelopmentRegion</key>
    <string>en</string>
    <key>CFBundleDisplayName</key>
    <string>Xu App Store</string>
    <key>CFBundleExecutable</key>
    <string>assets</string>
{icon_entry}    <key>CFBundleIdentifier</key>
    <string>org.xulang.assets</string>
    <key>CFBundleInfoDictionaryVersion</key>
    <string>6.0</string>
    <key>CFBundleName</key>
    <string>Assets</string>
    <key>CFBundlePackageType</key>
    <string>APPL</string>
    <key>CFBundleShortVersionString</key>
    <string>{version}</string>
    <key>CFBundleVersion</key>
    <string>{version}</string>
    <key>LSMinimumSystemVersion</key>
    <string>12.0</string>
    <key>NSHighResolutionCapable</key>
    <true/>
</dict>
</plist>
"""
    (contents / "Info.plist").write_text(plist, encoding="utf-8")
    if platform.system() == "Darwin" and shutil.which("codesign"):
        subprocess.run(["codesign", "--force", "--sign", "-", "--deep", str(app_dir)], check=True)
    print(f"PASS: Built macOS bundle {app_dir} (with bundled shared resources)")

    if install_app_path is not None:
        if install_app_path.exists():
            shutil.rmtree(install_app_path)
        install_app_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(app_dir, install_app_path, symlinks=True)
        print(f"PASS: Installed {install_app_path}")

    sums_file = out_dir / "SHA256SUMS.txt"
    if make_archive:
        arch = out_dir / f"assets-{version}-{target}-app.tar.gz"
        with tarfile.open(arch, "w:gz") as tf:
            tf.add(app_dir, arcname=app_dir.name)
        write_sha256_entry(sums_file, arch)
        print(f"PASS: Created {arch.name}")

    if platform.system() == "Darwin" and shutil.which("hdiutil"):
        with tempfile.TemporaryDirectory(prefix="assets-dmg-") as tmp:
            stage = Path(tmp) / "dmg"
            stage.mkdir(parents=True, exist_ok=True)
            shutil.copytree(app_dir, stage / "Assets.app", symlinks=True)
            (stage / "Applications").symlink_to("/Applications")
            dmg = out_dir / f"Assets-{version}-{target}.dmg"
            if dmg.exists():
                dmg.unlink()
            subprocess.run(["hdiutil", "create", "-volname", "Xu App Store", "-srcfolder", str(stage), "-ov", "-format", "UDZO", str(dmg)], check=True, stdout=subprocess.DEVNULL)
            if make_archive:
                write_sha256_entry(sums_file, dmg)
            print(f"PASS: Created {dmg.name}")

    if platform.system() == "Darwin" and shutil.which("pkgbuild"):
        pkg = out_dir / f"Assets-{version}-{target}.pkg"
        if pkg.exists():
            pkg.unlink()
        subprocess.run(["pkgbuild", "--component", str(app_dir), "--install-location", "/Applications", "--identifier", "org.xulang.assets", "--version", version, str(pkg)], check=True, stdout=subprocess.DEVNULL)
        if make_archive:
            write_sha256_entry(sums_file, pkg)
        print(f"PASS: Created {pkg.name}")
    return app_dir


def build_portable_dist(out_dir: Path, target: str, version: str, bin_path: Path, cli_bin: Path | None, make_archive: bool) -> Path:
    stage = out_dir / f"assets-{version}-{target}"
    if stage.exists():
        shutil.rmtree(stage)
    stage.mkdir(parents=True, exist_ok=True)

    is_win = target.startswith("windows-")
    store_name = "assets.exe" if is_win else "assets"
    dst_store = stage / store_name
    shutil.copy2(cli_bin if cli_bin is not None else bin_path, dst_store)
    if is_win:
        set_pe_gui_subsystem(dst_store)
    else:
        dst_store.chmod(0o755)

    # ALWAYS bundle shared resources inside the Store portable package
    copy_shared_resources(stage)
    for doc in ("LICENSE", "README.md", "README.zh-CN.md", "REFERENCES.md"):
        p = ROOT / doc
        if p.is_file():
            shutil.copy2(p, stage / doc)

    if is_win:
        ensure_windows_icon(stage / "Assets.ico")
        (stage / "install-windows.ps1").write_text(WINDOWS_INSTALL_PS1, encoding="utf-8")
        (stage / "uninstall-windows.ps1").write_text(WINDOWS_UNINSTALL_PS1, encoding="utf-8")
    elif target.startswith("linux-"):
        svg = ROOT / "site/assets/assets_mark.svg"
        if svg.is_file():
            shutil.copy2(svg, stage / "assets.svg")
        desktop = (
            "[Desktop Entry]\n"
            "Type=Application\n"
            "Name=Xu App Store\n"
            "Name[zh_CN]=锐派应用商店\n"
            "Comment=Xu Ecosystem App Store with Bundled Shared Assets\n"
            "Exec=assets --store\n"
            "Icon=assets\n"
            "Terminal=false\n"
            "Categories=System;Settings;Utility;\n"
        )
        (stage / "assets.desktop").write_text(desktop, encoding="utf-8")
        installer = """#!/bin/sh
set -eu
SRC_DIR="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
APP_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/xu/assets"
BIN_DIR="$HOME/.local/bin"
CFG_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/xu"
ICON_DIR="$HOME/.local/share/icons/hicolor/scalable/apps"
APPS_DIR="$HOME/.local/share/applications"
mkdir -p "$APP_DIR" "$BIN_DIR" "$CFG_DIR" "$ICON_DIR" "$APPS_DIR"
rm -rf "$APP_DIR"/*
cp -R "$SRC_DIR"/* "$APP_DIR/"
chmod +x "$APP_DIR/assets"
ln -sf "$APP_DIR/assets" "$BIN_DIR/assets"
ln -sf "$APP_DIR/assets" "$BIN_DIR/xu-assets"
for f in system.xun window_controls.conf store.xun; do
  [ -f "$CFG_DIR/$f" ] || [ ! -f "$APP_DIR/defaults/$f" ] || cp "$APP_DIR/defaults/$f" "$CFG_DIR/$f"
done
[ -f "$APP_DIR/assets.svg" ] && cp "$APP_DIR/assets.svg" "$ICON_DIR/assets.svg" || true
sed "s|^Exec=.*|Exec=$APP_DIR/assets --store|" "$APP_DIR/assets.desktop" > "$APPS_DIR/assets.desktop"
command -v update-desktop-database >/dev/null 2>&1 && update-desktop-database "$APPS_DIR" || true
echo "Installed Xu App Store (with shared resources) to $APP_DIR"
"""
        inst_p = stage / "install-desktop.sh"
        inst_p.write_text(installer, encoding="utf-8")
        inst_p.chmod(0o755)

    if make_archive:
        sums_file = out_dir / "SHA256SUMS.txt"
        if is_win:
            arch = out_dir / f"assets-{version}-{target}.zip"
            with zipfile.ZipFile(arch, "w", compression=zipfile.ZIP_DEFLATED) as zf:
                for p in sorted(stage.rglob("*")):
                    if p.is_file():
                        zf.write(p, p.relative_to(out_dir))
        else:
            arch = out_dir / f"assets-{version}-{target}.tar.gz"
            with tarfile.open(arch, "w:gz") as tf:
                tf.add(stage, arcname=stage.name)
        write_sha256_entry(sums_file, arch)
        print(f"PASS: Created {arch.name}")
    return stage


def build_windows_installer(out_dir: Path, target: str, version: str, stage_dir: Path, make_archive: bool) -> Path:
    """Pack single-file non-admin XUPACK02 Store installer bundling all shared resources."""
    xu_bin = find_xu_compiler()
    env = xu_build_env()
    setup_exe = (out_dir / f"Assets-{version}-{target}-setup.exe").resolve()
    with tempfile.TemporaryDirectory(prefix="assets-xupack-") as tmp:
        payload_dir = Path(tmp) / "payload"
        shutil.copytree(stage_dir, payload_dir, ignore=shutil.ignore_patterns("install-windows.ps1", "uninstall-windows.ps1"))
        cmd = [
            xu_bin, "setup", "pack", str((ROOT / "setup.xun").resolve()),
            "--version", version,
            "--target", target,
            "--format", "exe",
            "--source", str(payload_dir.resolve()),
            "--icon", str((ROOT / "assets/logo.png").resolve()),
            "--license", str((ROOT / "LICENSE").resolve()),
            "--path-dir", "",
            "--bin", "assets.exe",
            "-o", str(setup_exe),
        ]
        subprocess.run(cmd, cwd=ROOT, env=env, check=True)
    res = subprocess.run([xu_bin, "setup", "inspect", str(setup_exe), "--verify", "--json"], cwd=ROOT, env=env, capture_output=True, text=True)
    if res.returncode != 0:
        raise SystemExit(f"xu setup inspect --verify failed:\n{res.stdout}\n{res.stderr}")
    if make_archive:
        write_sha256_entry(out_dir / "SHA256SUMS.txt", setup_exe)
    print(f"PASS: Created Windows installer {setup_exe.name} (bundled shared resources, non-admin default)")
    return setup_exe


def _write_ar_archive(out_path: Path, members: list[tuple[str, bytes]]) -> None:
    chunks = [b"!<arch>\n"]
    for name, data in members:
        header = f"{name:<16}{0:<12}{0:<6}{0:<6}{0o100644:<8o}{len(data):<10}`\n".encode("ascii")
        chunks.append(header)
        chunks.append(data)
        if len(data) % 2 == 1:
            chunks.append(b"\n")
    out_path.write_bytes(b"".join(chunks))


def _tar_gz_root_dir(src_dir: Path, skip_top: set[str] | None = None) -> bytes:
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w", format=tarfile.GNU_FORMAT) as tf:
        for p in sorted(src_dir.rglob("*")):
            rel = p.relative_to(src_dir)
            if skip_top and rel.parts[0] in skip_top:
                continue
            arc = "./" + rel.as_posix()
            st = p.lstat()
            ti = tarfile.TarInfo(name=arc)
            ti.uid = 0
            ti.gid = 0
            ti.uname = "root"
            ti.gname = "root"
            ti.mtime = 0
            if p.is_symlink():
                ti.type = tarfile.SYMTYPE
                ti.linkname = os.readlink(p)
                ti.mode = 0o777
                tf.addfile(ti)
            elif p.is_dir():
                ti.type = tarfile.DIRTYPE
                ti.mode = 0o755
                tf.addfile(ti)
            elif p.is_file():
                data = p.read_bytes()
                ti.type = tarfile.REGTYPE
                ti.size = len(data)
                ti.mode = 0o755 if (st.st_mode & 0o111) else 0o644
                tf.addfile(ti, io.BytesIO(data))
    out = io.BytesIO()
    with gzip.GzipFile(filename="", mode="wb", fileobj=out, mtime=0) as gz:
        gz.write(buf.getvalue())
    return out.getvalue()


def _populate_linux_fhs(stage_dir: Path, pkg_root: Path) -> None:
    if pkg_root.exists():
        shutil.rmtree(pkg_root)
    usr_bin = pkg_root / "usr/bin"
    shared_dir = pkg_root / "usr/share/xu/assets"
    apps_dir = pkg_root / "usr/share/applications"
    icon_svg_dir = pkg_root / "usr/share/icons/hicolor/scalable/apps"
    icon_png_dir = pkg_root / "usr/share/icons/hicolor/256x256/apps"
    doc_dir = pkg_root / "usr/share/doc/xu-assets"
    for d in (usr_bin, shared_dir, apps_dir, icon_svg_dir, icon_png_dir, doc_dir):
        d.mkdir(parents=True, exist_ok=True)

    dst_bin = usr_bin / "assets"
    shutil.copy2(stage_dir / "assets", dst_bin)
    dst_bin.chmod(0o755)
    (usr_bin / "xu-assets").symlink_to("assets")

    shutil.copy2(stage_dir / "manifest.xun", shared_dir / "manifest.xun")
    for dname in ASSET_DIRS:
        shutil.copytree(stage_dir / dname, shared_dir / dname)

    svg = ROOT / "site/assets/assets_mark.svg"
    if svg.is_file():
        shutil.copy2(svg, icon_svg_dir / "org.xulang.assets.svg")
    png = ROOT / "assets/logo.png"
    if png.is_file():
        shutil.copy2(png, icon_png_dir / "org.xulang.assets.png")

    desktop = (
        "[Desktop Entry]\n"
        "Type=Application\n"
        "Name=Xu App Store\n"
        "Name[zh_CN]=锐派应用商店\n"
        "Comment=Xu Ecosystem App Store with Bundled Shared Assets\n"
        "Exec=/usr/bin/assets --store\n"
        "Icon=org.xulang.assets\n"
        "Terminal=false\n"
        "Categories=System;Settings;Utility;\n"
    )
    (apps_dir / "org.xulang.assets.desktop").write_text(desktop, encoding="utf-8")
    for doc in ("LICENSE", "README.md", "README.zh-CN.md", "REFERENCES.md"):
        p = ROOT / doc
        if p.is_file():
            shutil.copy2(p, doc_dir / doc)


def build_linux_installer(out_dir: Path, target: str, version: str, stage_dir: Path, make_archive: bool) -> Path:
    """Pack single-file zero-root XUPACK02 ELF installer for Linux."""
    xu_bin = find_xu_compiler()
    env = xu_build_env()
    setup_bin = (out_dir / f"Assets-{version}-{target}-setup").resolve()
    with tempfile.TemporaryDirectory(prefix="assets-linux-setup-") as tmp:
        payload_dir = Path(tmp) / "payload"
        shutil.copytree(stage_dir, payload_dir, ignore=shutil.ignore_patterns("install-desktop.sh", "assets.desktop"))
        cmd = [
            xu_bin, "setup", "pack", str((ROOT / "setup.xun").resolve()),
            "--version", version,
            "--target", target,
            "--format", "bin",
            "--source", str(payload_dir.resolve()),
            "--icon", str((ROOT / "assets/logo.png").resolve()),
            "--license", str((ROOT / "LICENSE").resolve()),
            "--path-dir", "",
            "--bin", "assets",
            "-o", str(setup_bin),
        ]
        subprocess.run(cmd, cwd=ROOT, env=env, check=True)
    setup_bin.chmod(0o755)
    res = subprocess.run([xu_bin, "setup", "inspect", str(setup_bin), "--verify", "--json"], cwd=ROOT, env=env, capture_output=True, text=True)
    if res.returncode != 0:
        raise SystemExit(f"xu setup inspect --verify failed:\n{res.stdout}\n{res.stderr}")
    if make_archive:
        write_sha256_entry(out_dir / "SHA256SUMS.txt", setup_bin)
    print(f"PASS: Created Linux installer {setup_bin.name}")
    return setup_bin


def build_deb(out_dir: Path, target: str, version: str, stage_dir: Path, make_archive: bool) -> Path:
    deb_arch, _ = LINUX_ARCH_MAP[target]
    deb_path = out_dir / f"xu-assets_{version}_{deb_arch}.deb"
    with tempfile.TemporaryDirectory(prefix="assets-deb-") as tmp:
        pkg_root = Path(tmp) / "pkg"
        _populate_linux_fhs(stage_dir, pkg_root)
        total_bytes = sum(p.stat().st_size for p in pkg_root.rglob("*") if p.is_file() and not p.is_symlink())
        installed_kb = max(1, (total_bytes + 1023) // 1024)
        debian_dir = pkg_root / "DEBIAN"
        debian_dir.mkdir(parents=True, exist_ok=True)
        control = (
            "Package: xu-assets\n"
            f"Version: {version}\n"
            "Section: utils\n"
            "Priority: optional\n"
            f"Architecture: {deb_arch}\n"
            f"Installed-Size: {installed_kb}\n"
            "Maintainer: Xu Language Project <support@ripetap.com>\n"
            "Homepage: https://assets.xulang.org\n"
            "Description: Xu App Store & Shared Resource Pack\n"
            " Versioned shared fonts, skins, lookup tables, unified system settings,\n"
            " brand assets, and the Xu App Store for the Xu desktop ecosystem.\n"
        )
        (debian_dir / "control").write_text(control, encoding="utf-8")
        if shutil.which("dpkg-deb"):
            subprocess.run(["dpkg-deb", "--root-owner-group", "--build", str(pkg_root), str(deb_path)], check=True)
        else:
            ctrl_tgz = _tar_gz_root_dir(debian_dir)
            data_tgz = _tar_gz_root_dir(pkg_root, skip_top={"DEBIAN"})
            _write_ar_archive(deb_path, [
                ("debian-binary", b"2.0\n"),
                ("control.tar.gz", ctrl_tgz),
                ("data.tar.gz", data_tgz),
            ])
    if make_archive:
        write_sha256_entry(out_dir / "SHA256SUMS.txt", deb_path)
    print(f"PASS: Created Debian package {deb_path.name}")
    return deb_path


def build_rpm(out_dir: Path, target: str, version: str, stage_dir: Path, make_archive: bool) -> Path:
    if not shutil.which("rpmbuild"):
        raise SystemExit("rpmbuild not found; install rpm package first")
    _, rpm_arch = LINUX_ARCH_MAP[target]
    rpm_path = out_dir / f"xu-assets-{version}-1.{rpm_arch}.rpm"
    with tempfile.TemporaryDirectory(prefix="assets-rpm-") as tmp:
        topdir = Path(tmp) / "rpmbuild"
        for sub in ("BUILD", "BUILDROOT", "RPMS", "SOURCES", "SPECS", "SRPMS"):
            (topdir / sub).mkdir(parents=True, exist_ok=True)
        pkg_root = topdir / "SOURCES/root"
        _populate_linux_fhs(stage_dir, pkg_root)
        file_lines = []
        for p in sorted(pkg_root.rglob("*")):
            if p.is_file() or p.is_symlink():
                file_lines.append("/" + p.relative_to(pkg_root).as_posix())
        spec_lines = [
            "%global debug_package %{nil}",
            "%define __os_install_post %{nil}",
            "%define _binaries_in_noarch_packages_terminate_build 0",
            "AutoReqProv: no",
            "Name: xu-assets",
            f"Version: {version}",
            "Release: 1",
            "Summary: Xu App Store & Shared Resource Pack",
            "License: MIT",
            "URL: https://assets.xulang.org",
            "",
            "%description",
            "Versioned shared fonts, skins, lookup tables, unified system settings,",
            "brand assets, and the Xu App Store for the Xu desktop ecosystem.",
            "",
            "%install",
            f"cp -a {pkg_root}/. %{{buildroot}}/",
            "",
            "%files",
            "%dir /usr/share/xu/assets",
            "%dir /usr/share/doc/xu-assets",
            *file_lines,
        ]
        spec_path = topdir / "SPECS/xu-assets.spec"
        spec_path.write_text("\n".join(spec_lines) + "\n", encoding="utf-8")
        subprocess.run(
            ["rpmbuild", "--define", f"_topdir {topdir}", "--target", f"{rpm_arch}-linux", "-bb", str(spec_path)],
            check=True,
        )
        built = sorted((topdir / "RPMS").rglob("*.rpm"))
        if not built:
            raise SystemExit("rpmbuild produced no .rpm output")
        shutil.copy2(built[0], rpm_path)
    if make_archive:
        write_sha256_entry(out_dir / "SHA256SUMS.txt", rpm_path)
    print(f"PASS: Created RPM package {rpm_path.name}")
    return rpm_path


def assemble_release(staged_dir: Path, out_dir: Path, tag: str, commit: str, receipt_path: Path | None) -> None:
    version = read_version()
    xu_ver = read_xu_version()
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    discovered: dict[str, Path] = {}
    for p in sorted(staged_dir.rglob("*")):
        if not p.is_file() or p.is_symlink():
            continue
        if p.name.endswith((".tar.gz", ".tar.zst", ".zip", ".dmg", ".pkg", ".deb", ".rpm", "-setup.exe", "-setup")) or p.name == "manifest.xun":
            discovered[p.name] = p
    archive_paths: list[Path] = []
    for name in sorted(discovered):
        dst = out_dir / name
        shutil.copy2(discovered[name], dst)
        archive_paths.append(dst)
    sums_lines = [f"{file_sha256(p)}  {p.name}" for p in archive_paths]
    (out_dir / "SHA256SUMS.txt").write_text("\n".join(sums_lines) + "\n", encoding="utf-8")
    (out_dir / "SHA256SUMS").write_text("\n".join(sums_lines) + "\n", encoding="utf-8")
    notes = [
        f"# Xu App Store & Shared Assets {tag}",
        "",
        f"- **Version**: `{version}`",
        f"- **Pinned Xu SDK**: `v{xu_ver}`",
        f"- **Source commit**: `{commit}`",
        f"- **Catalog URL**: https://assets.xulang.org/catalog.xun",
        f"- **Feedback Email**: `support@ripetap.com`",
        "",
        "All **Xu App Store** installers (`Assets-*-windows-*-setup.exe`, `Assets-*-linux-*-setup`, `xu-assets_*.deb`, `xu-assets-*.rpm`, `.dmg`, `.pkg`, portable `.tar.gz`/`.zip`) bundle the complete shared resources (`fonts/`, `skins/`, `tables/`, `defaults/`, `brand/`, `manifest.xun`) inside the package. Windows installs per-user into `%LOCALAPPDATA%\\Xu\\assets` with zero administrator privileges required; Debian/RPM packages install shared assets to `/usr/share/xu/assets`.",
        "",
        "## Artifacts",
        "",
        "| File | SHA-256 |",
        "| --- | --- |",
    ]
    for p in archive_paths:
        notes.append(f"| `{p.name}` | `{file_sha256(p)}` |")
    (out_dir / "RELEASE_NOTES.md").write_text("\n".join(notes) + "\n", encoding="utf-8")
    if receipt_path is not None:
        receipt_path.parent.mkdir(parents=True, exist_ok=True)
        receipt_path.write_text(json.dumps({
            "tag": tag,
            "version": version,
            "source_commit": commit,
            "assets": {p.name: {"size": p.stat().st_size, "sha256": file_sha256(p)} for p in archive_paths},
        }, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--target", choices=sorted(TARGET_BINS))
    ap.add_argument("--bin", type=Path)
    ap.add_argument("--cli-bin", type=Path)
    ap.add_argument("--out-dir", type=Path, default=ROOT / "dist")
    ap.add_argument("--archive", action="store_true")
    ap.add_argument("--macos-app", action="store_true")
    ap.add_argument("--install-app", type=Path)
    ap.add_argument("--windows-installer", action="store_true")
    ap.add_argument("--linux-installer", action="store_true")
    ap.add_argument("--deb", action="store_true")
    ap.add_argument("--rpm", action="store_true")
    ap.add_argument("--linux-packages", action="store_true")
    ap.add_argument("--assemble", action="store_true")
    ap.add_argument("--staged-dir", type=Path)
    ap.add_argument("--tag")
    ap.add_argument("--commit", default="local")
    ap.add_argument("--receipt", type=Path)
    args = ap.parse_args()

    if args.assemble:
        if not args.staged_dir or not args.tag:
            raise SystemExit("--assemble requires --staged-dir and --tag")
        assemble_release(args.staged_dir, args.out_dir, args.tag, args.commit, args.receipt)
        return 0
    if not args.target or not args.bin:
        raise SystemExit("--target and --bin are required")
    version = read_version()
    args.out_dir.mkdir(parents=True, exist_ok=True)
    stage = build_portable_dist(args.out_dir, args.target, version, args.bin, args.cli_bin, args.archive)
    if args.macos_app and args.target.startswith("macos-"):
        build_macos_app(args.out_dir, args.target, version, args.bin, args.archive, args.install_app)
    if args.windows_installer and args.target.startswith("windows-"):
        build_windows_installer(args.out_dir, args.target, version, stage, args.archive)
    if args.target.startswith("linux-"):
        if args.linux_installer or args.linux_packages:
            build_linux_installer(args.out_dir, args.target, version, stage, args.archive)
        if args.deb or args.linux_packages:
            build_deb(args.out_dir, args.target, version, stage, args.archive)
        if args.rpm or args.linux_packages:
            build_rpm(args.out_dir, args.target, version, stage, args.archive)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
