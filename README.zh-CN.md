# `assets` — 锐派应用商店与统一系统设置

`assets`（`org.xulang.assets`，`v0.1.1`）是面向 Xu 桌面与 XUOS 生态（`folio`、`forge`、`prompt`、`horizon`、`xubox`、`nexus`、`xum`、`xuos`）的一站式**锐派应用商店**、共享字体主题包与统一系统设置中心。

一次安装即可在一个地方浏览、安装和更新生态里的全部应用；字体与主题只需安装一次即可全局复用，省空间、省流量，也让所有应用外观保持统一。

## 核心用途与优点

- **一站式管理应用** — 在线浏览最新应用列表，一键安装、打开、更新或卸载，每次下载都会自动校验完整性。
- **一次安装，全局复用** — 共享字体与主题集中存放，其他应用无需重复打包字体，安装包更小、界面风格更一致。
- **一次设置，全生态生效** — 统一管理深浅色主题、强调色、字号、显示语言、窗口按钮与全局更新偏好。
- **安装省心，不丢配置** — Windows 默认免管理员权限安装，Linux 支持 `.deb`、`.rpm` 与免 root 通用安装器；升级不会覆盖个人设置。

## 内容组成

- `fonts/` — 共享界面、等宽、中文与图标字体（`font.ttf`、`mono.ttf`、`cjk.ttf`、`icons.ttf`、`FONT_LICENSE.txt`）
- `skins/` — 开箱即用的外观皮肤（`aurora-grid`、`cyber-amber`、`sakura-glass`）
- `tables/` — 共享编码转换表（`gbk_u16.bin`）
- `defaults/` — 默认设置模板（`system.xun`、`window_controls.conf`、`store.xun`）与内置离线应用目录（`store_catalog.xun`）
- `brand/` — 官方品牌 Logo（`logo.png`）与锐派微信赞赏码（`sponsor_qr.png`）
- `manifest.xun` — 全量文件校验清单与大小记录
- `assets` — 简洁易用的**锐派应用商店**界面、**系统设置**窗口与命令行工具

## 在线配置源与反馈渠道

- 在线应用目录：`https://assets.xulang.org/catalog.xun`
- 资源校验清单：`https://assets.xulang.org/manifest.xun`
- 商店默认配置：`https://assets.xulang.org/store.xun`
- 国内赞赏码（微信）：`https://assets.xulang.org/sponsor_qr.png`
- 海外赞赏（Ko-fi）：`https://ko-fi.com/ripetap`
- 客户使用反馈邮箱：`nouoxu@gmail.com`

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
| **macOS** (`arm64` / `x64`) | `Assets-0.1.1-macos-*.dmg` / `.pkg` / `-app.tar.gz` | `Assets.app`（支持 `brew install --cask nouoxu/tap/assets`） |
| **Windows** (`x64` / `arm64`) | `Assets-0.1.1-windows-*-setup.exe` / `.zip` | 默认按当前用户免管理员安装至 `%LOCALAPPDATA%\Xu\assets`（`asInvoker`） |
| **Linux** (`x64` / `arm64` / `riscv64` / `loongarch64`) | `xu-assets_0.1.1_*.deb` / `xu-assets-0.1.1-1.*.rpm` / `Assets-0.1.1-linux-*-setup` / `.tar.gz` | `.deb`/`.rpm` 将共享资源安装至 `/usr/share/xu/assets`；`-setup` 支持用户级免 root 安装 |
| **XUOS** (`xuos-x64` / `xuos-arm64`) | `assets-0.1.1-xuos-*.tar.gz` | 独立 Ring-3 `.xex` |
| **纯共享资源包** | `assets-0.1.1.tar.gz` / `.tar.zst` | 用于 CI 与自动化安装的确定性 SHA-256 校验包 |

## 构建与验证

```bash
make manifest verify pack build check smoke install
```

字体许可与技术标准参考见 [REFERENCES.md](REFERENCES.md)。
