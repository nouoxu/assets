# `assets` — Xu Shared Resource Pack & Unified System Config

`assets` (`org.xulang.assets`, `v0.1.0`) is the versioned, independently updatable shared resource pack and unified system configuration app for the Xu desktop & XuOS ecosystem (`folio`, `forge`, `prompt`, `horizon`, and `xuos`).

## What's Inside

- `fonts/` — Shared TTF font pack (`font.ttf`, `mono.ttf`, `cjk.ttf`, `icons.ttf`, `FONT_LICENSE.txt`)
- `skins/` — Shared Forge/UI skins (`aurora-grid`, `cyber-amber`, `sakura-glass`)
- `tables/` — Shared lookup tables (`gbk_u16.bin`)
- `defaults/` — Canonical `system.xun` and legacy `window_controls.conf` defaults
- `assets` — Pure-Xu CLI & native GUI **System Settings & Asset Manager** app

## Usage

```bash
assets --settings                  # Open native GUI System Settings
assets status [--json]             # Show installed version & font status
assets config get [key]            # Read ~/.config/xu/system.xun
assets config set theme light      # Update system.xun + window_controls.conf
assets verify                      # Verify SHA-256 against manifest.xun
assets update --check              # Check for newer release
assets update                      # Download, verify & atomically upgrade
```

## Build & Install

```bash
make manifest verify pack build check smoke install
```

See [REFERENCES.md](REFERENCES.md) for font licenses and standards references.
