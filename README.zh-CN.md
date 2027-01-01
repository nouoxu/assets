# `assets` — 锐派应用商店、共享资源包与统一系统配置中心

`assets`（`org.xulang.assets`，`v0.1.0`）是 Xu 桌面与 XUOS 生态（`folio`、`forge`、`prompt`、`horizon`、`xubox`、`nexus`、`xum`、`xuos`）的**锐派应用商店**、独立版本化共享资源包与统一系统配置应用。

每个商店安装包均已内置完整共享资源，一次安装即可供生态内所有应用直接复用，无需重复下载字体。

## 内容组成

- `fonts/` — 共享字体包（`font.ttf`、`mono.ttf`、`cjk.ttf`、`icons.ttf`、`FONT_LICENSE.txt`）
- `skins/` — 共享皮肤（`aurora-grid`、`cyber-amber`、`sakura-glass`）
- `tables/` — 共享编码转换表（`gbk_u16.bin`）
- `defaults/` — 统一配置默认模板（`system.xun`、`window_controls.conf`、`store.xun`、内置离线目录 `store_catalog.xun`）
- `brand/` — 官方品牌 Logo（`logo.png`）与锐派微信赞赏码（`sponsor_qr.png`）
- `manifest.xun` — 全量文件字节大小与 SHA-256 校验清单
- `assets` — 纯 Xu 编写的极简**锐派应用商店** GUI、**系统设置**与命令行管理工具

## 在线配置源与反馈渠道

- 在线应用目录：`https://assets.xulang.org/catalog.xun`
- 资源校验清单：`https://assets.xulang.org/manifest.xun`
- 商店默认配置：`https://assets.xulang.org/store.xun`
- 国内赞赏码（微信）：`https://assets.xulang.org/sponsor_qr.png`
- 海外赞赏（Ko-fi）：`https://ko-fi.com/ripetap`
- 客户使用反馈邮箱：`support@ripetap.com`

## 常用命令

```bash
assets --store                     # 打开极简锐派应用商店 GUI
assets --settings                  # 打开原生系统设置 GUI
assets store list                  # 查看应用目录与本地安装状态
assets store refresh               # 从 assets.xulang.org 刷新最新目录
assets store install folio         # 下载、SHA-256 校验并安装 Folio（归藏）
assets store update                # 更新商店托管的全部应用
assets store uninstall folio       # 卸载商店托管的应用
assets store config                # 查看商店源与镜像配置
assets status [--json]             # 查看已安装版本与字体状态
assets config get [key]            # 读取统一配置 ~/.config/xu/system.xun
assets config set theme light      # 写入 system.xun 并同步 window_controls.conf
assets verify                      # 对照 manifest.xun 校验 SHA-256
assets update --check              # 检查共享资源新版本
assets update                      # 下载、校验并原子升级（不覆盖用户配置）
```

## 跨平台安装包

从 [GitHub Releases](https://github.com/nouoxu/assets/releases/latest) 或 [assets.xulang.org/zh/install/](https://assets.xulang.org/zh/install/) 下载：

| 平台 | 发行包 | 说明 |
| --- | --- | --- |
| **macOS** (`arm64` / `x64`) | `Assets-0.1.0-macos-*.dmg` / `.pkg` / `-app.tar.gz` | `Assets.app`（支持 `brew install --cask nouoxu/tap/assets`） |
| **Windows** (`x64` / `arm64`) | `Assets-0.1.0-windows-*-setup.exe` / `.zip` | 默认按当前用户免管理员安装至 `%LOCALAPPDATA%\Xu\assets`（`asInvoker`） |
| **Linux** (`x64` / `arm64` / `riscv64` / `loongarch64`) | `xu-assets_0.1.0_*.deb` / `xu-assets-0.1.0-1.*.rpm` / `Assets-0.1.0-linux-*-setup` / `.tar.gz` | `.deb`/`.rpm` 将共享资源安装至 `/usr/share/xu/assets`；`-setup` 支持用户级免 root 安装 |
| **XUOS** (`xuos-x64` / `xuos-arm64`) | `assets-0.1.0-xuos-*.tar.gz` | 独立 Ring-3 `.xex` |
| **纯共享资源包** | `assets-0.1.0.tar.gz` / `.tar.zst` | 用于 CI 与自动化安装的确定性 SHA-256 校验包 |

## 构建与验证

```bash
make manifest verify pack build check smoke install
```

字体许可与技术标准参考见 [REFERENCES.md](REFERENCES.md)。
