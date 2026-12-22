# Menyoo 可视化安装程序

参考 [VODKA 启动器](https://github.com/skuza-oss/vodka)（`launcher/`，Tauri + 原生 TS/CSS）的视觉与交互，为 [Menyoo DX12](https://github.com/joeplenty/menyoo-dx12) 做的桌面可视化安装器（非官方）：把上游安装脚本 `scripts\install.ps1` 的命令行流程做成图形界面，并补上安装包目录定位、更新校验与回滚、备份保护和防火墙管理。

- **实现**：Python 后端（仅标准库）+ PySide6（Qt Widgets）原生窗口；PyInstaller 打包为单文件 `MenyooDX12Installer.exe`，无控制台、无需 Node / 浏览器 / 额外运行时
- **界面**：左侧 212px 导航轨 + 52px 顶栏、细线卡片、单一强调色；三套主题（霓虹夜 / 晴空 / 罪恶都市），并记住上次配色
- **语言**：简体中文
- **发布**：v1.1.1，单文件 `MenyooDX12Installer.exe`（约 39 MB，内嵌多尺寸图标），见本仓库 Releases
- **许可**：本仓库暂未附带 LICENSE 文件（默认保留所有权利）；上游 [Menyoo DX12](https://github.com/joeplenty/menyoo-dx12) 的脚本与发行包遵循其仓库许可

> **免责声明**：本项目为非官方社区工具，与 [Menyoo DX12](https://github.com/joeplenty/menyoo-dx12) 上游项目及所参考的 [VODKA 启动器](https://github.com/skuza-oss/vodka) 官方均无关联；不提供、不包含任何游戏文件或绕过授权的内容，游戏本体与 Menyoo DX12 发行包需自备。使用前请遵守所在地区法律与相关许可。

![安装向导](screenshots/01-install.png)

## 界面预览

| 更新范围选择 | 镜像加速与请求预览 |
|---|---|
| ![更新范围](screenshots/02-update-scope.png) | ![镜像加速](screenshots/03-update-mirror.png) |

| 未定位安装包（安装页） | 未定位安装包（更新页） |
|---|---|
| ![未定位安装包-安装页](screenshots/04-install-nopkg.png) | ![未定位安装包-更新页](screenshots/05-update-nopkg.png) |

## 功能特性

- **安装包目录定位**：不要求 exe 与 Menyoo DX12 发行包放在一起。按“记住的位置（手动指定优先）→ 环境变量 `MENYOO_PKG` → exe 同目录 → 邻近目录 → D/E/F/G 浅层扫描”查找；首页与更新页提供「自动扫描」「更换目录…」，旧路径失效时自动重定位并提示。
- **安装向导（7 步）**：环境检测 → 安装模式（Trainer / Online Co-Op / Both）→ 运行器目录 → 注入方式（`dxgi.dll` / `version.dll` / `mods\MenyooDX12.dll`）→ 选项与预置参数 → 真实安装进度 → 完成；可选 Chaos & Fun Pack 与联机防火墙规则（UAC）。
- **参数预置**：语言、菜单开关键（F7 等）、HUD 与玩法开关写入 `menyooConfig.ini`，写入前自动备份为 `*.installer-backup-*`。
- **更新与修复**：更新范围分为「本地安装包（Menyoo 目录）」与「已安装运行器位置」两组，可分别取消；顺序固定为先释放本地安装包目录、再用新版脚本覆盖运行器。下载支持官方直连或镜像前缀加速（gh-proxy.com / ghfast.top / mirror.ghproxy.com / 自定义）；强制比对官方 `SHA256SUMS.txt`；释放时调用新版 `install.ps1` 内与官方 `Update-Menyoo.cmd` 相同的同步规则，保留配置、存档、脚本、插件、服装等用户数据及其他文件；仅将差异文件备份到 `backup\pkg-<旧版本>-<时间戳>\`，失败或取消自动回滚。
- **卸载与备份**：危险操作确认弹窗（勾选确认项后才可执行）；调用官方卸载脚本，卸载前把用户数据备份到 `Menyoo-Backup-*`。
- **防火墙与工具**：添加 / 移除 `Menyoo DX12 Co-Op UDP`（UDP 7788, 27016–27020）入站规则、不带游戏启动桌面预览、启动运行器、查看会话日志。
- **主题与配色**：霓虹夜 / 晴空 / 罪恶都市三套主题，点击即生效并写入 `settings.json` 的 `theme`；启动时恢复。

## 使用

1. 自备并解压上游 Menyoo DX12 发行包（目录需包含 `dxgi.dll` 与 `scripts\install.ps1`，目录名不限）。
2. 从 Releases 下载 `MenyooDX12Installer.exe`，放到任意位置运行；若未自动找到 Menyoo 目录，在首页点「自动扫描」或「更换目录…」指定。
3. 安装向导里选择目标**运行器目录**（如 `Vodka`、`Larp\bin`、`LarpCity` 等，而不是原始游戏数据目录），按步骤执行。
4. 更新时进入「更新与修复」，勾选要更新的本地安装包与 / 或已安装运行器位置；记得先关闭游戏与运行器。

程序缓存、配置、备份均保存在 exe 旁的 `MenyooDX12InstallerData\`，不写注册表、不常驻后台：

```
<exe 所在目录>\
├─ MenyooDX12Installer.exe
└─ MenyooDX12InstallerData\
   ├─ settings.json          # packageDir / packageLocked / history / theme
   ├─ installer.log          # 操作日志
   ├─ temp\                  # 下载与解压临时目录（结束即清理）
   └─ backup\pkg-*\          # 更新时仅备份差异文件（保留最近一份）
```

## 运行环境

- Windows 10 / 11 x64；运行 exe 无需 Python 等额外运行时，从源码运行需 Python 3.10+ 与 `PySide6-Essentials`，打包需 `pyinstaller`。
- 实际写入依赖本地 Menyoo DX12 发行包内的 `scripts\install.ps1`；界面只负责调用、参数整理与日志分类着色。

## 开发 / 打包

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install PySide6-Essentials pyinstaller

# 直接运行源码
.venv\Scripts\python app.py

# 打包单文件 exe（内嵌图标）
.venv\Scripts\python -m PyInstaller --noconfirm --onefile --windowed --name MenyooDX12Installer --icon icon.ico --add-data "icon.ico;." app.py
```

### 仓库结构

| 文件 | 说明 |
|---|---|
| `app.py` | PySide6（Qt Widgets）界面层：导航骨架、三套主题 QSS、安装向导、更新 / 卸载 / 工具 / 关于页、任务线程轮询 |
| `core.py` | 仅用 Python 标准库的后端：包目录发现与配置、运行器与安装检测、调用 `install.ps1` 执行安装 / 卸载 / 防火墙、GitHub Release 检查与镜像测速、下载校验、备份回滚、释放包目录 |
| `icon.ico` | 应用图标（多尺寸 256–16） |
| `screenshots/` | 界面预览截图 |

### 调试参数

- `MenyooDX12Installer.exe --selftest`：不显示窗口，把检测结果写入 `MenyooDX12InstallerData\selftest.txt`
- `MenyooDX12Installer.exe --screenshot <目录>`：渲染各页面截图
- `MenyooDX12Installer.exe --theme light|vice`：临时覆盖主题（不写回已保存配色）

## 版本说明

### v1.1.1
- 7 步安装向导、三套主题（记住上次配色）、安装包目录自动扫描 / 手动指定并记住
- 更新范围分组：先释放本地安装包目录（官方同步规则、差异备份、失败回滚），再覆盖运行器
- 官方直连 / 镜像加速（可测速）+ 强制 `SHA256SUMS.txt` 校验
- 卸载前备份、联机防火墙规则、桌面预览、会话日志

## 注意

- 更新与安装依赖上游 Menyoo DX12 的 GitHub Releases 与发行包自带 `scripts\install.ps1`；脚本输出为英文，界面只负责调用与分类着色。
- 游戏或运行器正在运行时文件可能被占用；更新 / 安装前请关闭游戏与运行器；若被杀毒软件拦截请放行或查看日志。
- 镜像加速仅为第三方前缀代理，可能缓存滞后或不可用；下载后始终强制校验 SHA256，不一致会中止。
- exe 未做代码签名，首次运行可能触发 SmartScreen，请选择「更多信息 → 仍要运行」。
- 仅用于合法自备的软件与离线 / 自建联机场景，请勿注入带反作弊的线上环境。

## 致谢

- 上游项目：[Menyoo DX12](https://github.com/joeplenty/menyoo-dx12)
- 设计参考：[VODKA 启动器](https://github.com/skuza-oss/vodka)
- UI 框架：[PySide6](https://doc.qt.io/qtforpython-6/) · 打包：[PyInstaller](https://pyinstaller.org/)
