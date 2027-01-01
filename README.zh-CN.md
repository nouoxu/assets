# `assets` — Xu 共享资源包与统一系统配置中心

`assets`（`org.xulang.assets`，`v0.1.0`）是 Xu 桌面与 XuOS 生态（`folio`、`forge`、`prompt`、`horizon`、`xuos`）的独立版本化共享资源包与统一系统配置应用。

## 内容组成

- `fonts/` — 共享字体包（`font.ttf`、`mono.ttf`、`cjk.ttf`、`icons.ttf`、`FONT_LICENSE.txt`）
- `skins/` — 共享皮肤（`aurora-grid`、`cyber-amber`、`sakura-glass`）
- `tables/` — 共享编码转换表（`gbk_u16.bin`）
- `defaults/` — 统一系统配置默认模板（`system.xun`、`window_controls.conf`）
- `assets` — 纯 Xu 编写的 CLI 与原生 GUI **系统设置与资源包管理应用**

## 常用命令

```bash
assets --settings                  # 打开原生系统设置 GUI
assets status [--json]             # 查看已安装版本与字体状态
assets config get [key]            # 读取统一配置 ~/.config/xu/system.xun
assets config set theme light      # 写入 system.xun 并同步 window_controls.conf
assets verify                      # 对照 manifest.xun 校验 SHA-256
assets update --check              # 检查新版本
assets update                      # 下载、校验并原子升级（不覆盖用户配置）
```

## 构建与安装

```bash
make manifest verify pack build check smoke install
```

字体许可与技术标准参考见 [REFERENCES.md](REFERENCES.md)。
