# `assets` — Xu App Store & Unified System Settings

`assets` (`org.xulang.assets`, `v0.1.1`) is the one-stop **Xu App Store**, shared font & theme pack, and unified settings hub for the Xu desktop & XUOS ecosystem (`folio`, `forge`, `prompt`, `horizon`, `xubox`, `nexus`, `xum`, and `xuos`).

Install it once to discover, install, and update apps in one place — shared fonts and themes are downloaded once and reused across every app, keeping downloads small and giving all apps a consistent look.

## Why Use It

- **One place for all apps** — Browse the live app catalog, install, open, update, or remove apps with automatic download integrity checks.
- **Smaller downloads, consistent look** — Shared fonts and themes install once so companion apps never duplicate font files and always feel cohesive.
- **Set appearance once, apply everywhere** — Configure light/dark mode, accent color, font size, language, window buttons, and update preferences in a single Settings panel.
- **Easy, safe installation** — Per-user Windows installer requires no administrator rights; Linux supports `.deb`, `.rpm`, and zero-root universal setup; updates preserve your personal settings.

## What's Inside

- `fonts/` — Shared UI, monospace, CJK, and icon fonts (`font.ttf`, `mono.ttf`, `cjk.ttf`, `icons.ttf`, `FONT_LICENSE.txt`)
- `skins/` — Ready-to-use appearance themes (`aurora-grid`, `cyber-amber`, `sakura-glass`)
- `tables/` — Shared Chinese/Unicode text encoding table (`gbk_u16.bin`)
- `defaults/` — Default settings (`system.xun`, `window_controls.conf`, `store.xun`) and bundled offline app catalog (`store_catalog.xun`)
- `brand/` — Official RipeTap `logo.png` and WeChat Sponsor QR (`sponsor_qr.png`)
- `manifest.xun` — File list with integrity checksums and sizes
- `assets` — Minimalist **Xu App Store** app, **System Settings** window, and command-line helper

## Remote Endpoints & Feedback

- Live app catalog: `https://assets.xulang.org/catalog.xun`
- Shared asset manifest: `https://assets.xulang.org/manifest.xun`
- Default store config: `https://assets.xulang.org/store.xun`
- Sponsor QR (CN): `https://assets.xulang.org/sponsor_qr.png`
- International support (Ko-fi): `https://ko-fi.com/ripetap`
- Customer feedback email: `nouoxu@gmail.com`

## Usage

```bash
assets --store                     # Open minimalist Xu App Store GUI
assets --settings                  # Open native GUI System Settings
assets store list                  # List catalog apps & installed status
assets store refresh               # Fetch latest catalog.xun from assets.xulang.org
assets store install folio         # Download, SHA-256 verify & install Folio
assets store update                # Upgrade all Store-managed apps
assets store uninstall folio       # Uninstall a Store-managed app
assets store config                # Inspect Store catalog & mirror settings
assets status [--json]             # Show installed version & font status
assets config get [key]            # Read ~/.config/xu/system.xun
assets config set theme light      # Update system.xun + window_controls.conf
assets verify                      # Verify SHA-256 against manifest.xun
assets update --check              # Check for newer shared assets release
assets update                      # Download, verify & atomically upgrade
```

## Cross-Platform Installers

Download from [GitHub Releases](https://github.com/nouoxu/assets/releases/latest) or visit [assets.xulang.org/install/](https://assets.xulang.org/install/):

| Platform | Packages | Notes |
| --- | --- | --- |
| **macOS** (`arm64` / `x64`) | `Assets-0.1.1-macos-*.dmg` / `.pkg` / `-app.tar.gz` | `Assets.app` (also via `brew install --cask nouoxu/tap/assets`) |
| **Windows** (`x64` / `arm64`) | `Assets-0.1.1-windows-*-setup.exe` / `.zip` | Per-user `asInvoker` install into `%LOCALAPPDATA%\Xu\assets` (**no admin required**) |
| **Linux** (`x64` / `arm64` / `riscv64` / `loongarch64`) | `xu-assets_0.1.1_*.deb` / `xu-assets-0.1.1-1.*.rpm` / `Assets-0.1.1-linux-*-setup` / `.tar.gz` | `.deb`/`.rpm` install shared assets to `/usr/share/xu/assets`; `-setup` installs per-user |
| **XUOS** (`xuos-x64` / `xuos-arm64`) | `assets-0.1.1-xuos-*.tar.gz` | Freestanding Ring-3 `.xex` |
| **Resource Pack Only** | `assets-0.1.1.tar.gz` / `.tar.zst` | Deterministic SHA-256 verified archive for CI & automated setups |

## Build & Verify

```bash
make manifest verify pack build check smoke install
```

See [REFERENCES.md](REFERENCES.md) for font licenses and technical standards.
