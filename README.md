# `assets` — Xu App Store, Shared Resource Pack & Unified System Config

`assets` (`org.xulang.assets`, `v0.1.0`) is the **Xu App Store** and versioned shared resource pack / unified system configuration center for the Xu desktop & XUOS ecosystem (`folio`, `forge`, `prompt`, `horizon`, `xubox`, `nexus`, `xum`, and `xuos`).

Every Store installer bundles the complete shared resource pack once, so companion apps stay lightweight with zero duplicate fonts.

## What's Inside

- `fonts/` — Shared TTF font pack (`font.ttf`, `mono.ttf`, `cjk.ttf`, `icons.ttf`, `FONT_LICENSE.txt`)
- `skins/` — Shared skins (`aurora-grid`, `cyber-amber`, `sakura-glass`)
- `tables/` — Shared encoding lookup tables (`gbk_u16.bin`)
- `defaults/` — Canonical `system.xun`, legacy `window_controls.conf`, `store.xun`, and bundled fallback `store_catalog.xun`
- `brand/` — Official RipeTap `logo.png` and WeChat Sponsor QR (`sponsor_qr.png`)
- `manifest.xun` — SHA-256 and byte-size manifest for integrity verification
- `assets` — Pure-Xu minimalist **Xu App Store** GUI, **System Settings**, and CLI package manager

## Remote Endpoints & Feedback

- Live app catalog: `https://assets.xulang.org/catalog.xun`
- Shared asset manifest: `https://assets.xulang.org/manifest.xun`
- Default store config: `https://assets.xulang.org/store.xun`
- Sponsor QR (CN): `https://assets.xulang.org/sponsor_qr.png`
- International support (Ko-fi): `https://ko-fi.com/ripetap`
- Customer feedback email: `support@ripetap.com`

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
| **macOS** (`arm64` / `x64`) | `Assets-0.1.0-macos-*.dmg` / `.pkg` / `-app.tar.gz` | `Assets.app` (also via `brew install --cask nouoxu/tap/assets`) |
| **Windows** (`x64` / `arm64`) | `Assets-0.1.0-windows-*-setup.exe` / `.zip` | Per-user `asInvoker` install into `%LOCALAPPDATA%\Xu\assets` (**no admin required**) |
| **Linux** (`x64` / `arm64` / `riscv64` / `loongarch64`) | `xu-assets_0.1.0_*.deb` / `xu-assets-0.1.0-1.*.rpm` / `Assets-0.1.0-linux-*-setup` / `.tar.gz` | `.deb`/`.rpm` install shared assets to `/usr/share/xu/assets`; `-setup` installs per-user |
| **XUOS** (`xuos-x64` / `xuos-arm64`) | `assets-0.1.0-xuos-*.tar.gz` | Freestanding Ring-3 `.xex` |
| **Resource Pack Only** | `assets-0.1.0.tar.gz` / `.tar.zst` | Deterministic SHA-256 verified archive for CI & automated setups |

## Build & Verify

```bash
make manifest verify pack build check smoke install
```

See [REFERENCES.md](REFERENCES.md) for font licenses and technical standards.
