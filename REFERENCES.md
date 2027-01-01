# References & Acknowledgments

This repository distributes shared assets and standards-based tooling for the Xu ecosystem.

## Standards & Specifications

- **Semantic Versioning 2.0.0** — Tom Preston-Werner, https://semver.org/ (implemented in `core/model.xu` and `scripts/install.py`).
- **SHA-256 (FIPS PUB 180-4)** — NIST Secure Hash Standard, https://csrc.nist.gov/publications/detail/fips/180/4/final (used for asset manifest verification in `scripts/gen_manifest.py`, `scripts/verify.py`, and `platform/updater.xu`).
- **GZIP File Format (RFC 1952)** — P. Deutsch, https://datatracker.ietf.org/doc/html/rfc1952 (used for release archive packaging and pure-Xu updates in `scripts/pack.py`, `platform/updater.xu`, and `platform/store_install.xu`).
- **DEFLATE Compressed Data Format (RFC 1951)** — P. Deutsch, https://datatracker.ietf.org/doc/html/rfc1951 (used via `#compress/gzip` and `#archive/zip` for in-Store app extraction in `platform/store_install.xu`).
- **PKWARE ZIP File Format Specification (APPNOTE.TXT)** — PKWARE Inc., https://pkware.cachefly.net/webdocs/casestudies/APPNOTE.TXT (used via `#archive/zip` for Windows in-Store package extraction in `platform/store_install.xu`).
- **POSIX.1-2024 / USTAR Archive Format** — IEEE Std 1003.1 (used in `scripts/pack.py`, `platform/updater.xu`, and `platform/store_install.xu`).
- **XDG Base Directory Specification** — freedesktop.org, https://specifications.freedesktop.org/basedir-spec/latest/ (used for Linux shared asset and config paths in `platform/paths.xu` and `scripts/install.py`).

## Shared Font Assets

- Licensing terms for `fonts/font.ttf`, `fonts/mono.ttf`, `fonts/cjk.ttf`, and `fonts/icons.ttf` are documented verbatim in [`fonts/FONT_LICENSE.txt`](fonts/FONT_LICENSE.txt).
