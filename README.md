<!-- Based on davdxpx/peanuts-native-builder (GPL-3.0-only) -->
<h1 align="center">Peanuts Native Builder（简体中文版）</h1>

<p align="center">
  在 Windows 或 Linux 电脑上构建 <a href="https://github.com/igawa6/peanuts-native">Peanuts Native</a> 包，并管理运行它们的 Android 设备。
</p>

<p align="center">
  <a href="https://github.com/davdxpx/peanuts-native-builder/releases/latest"><img alt="上游最新版本" src="https://img.shields.io/github/v/release/davdxpx/peanuts-native-builder?label=release&color=brightgreen"></a>
  <a href="https://github.com/davdxpx/peanuts-native-builder/releases"><img alt="上游下载量" src="https://img.shields.io/github/downloads/davdxpx/peanuts-native-builder/total"></a>
  <a href="LICENSE"><img alt="许可证" src="https://img.shields.io/github/license/davdxpx/peanuts-native-builder?color=blue"></a>
  <img alt="平台" src="https://img.shields.io/badge/platform-Windows%2010%20%7C%2011%20x64%20%7C%20Linux%20x86__64-0078D6">
</p>

<p align="center">
  <img src="docs/builder-library-zh-1.4.8.png" alt="库页面：已构建的游戏、版本与就绪状态" width="760">
</p>

电脑构建游戏比手机快得多。把游戏拖到窗口里，点击构建，构建器就会把它复制到每一台需要的设备上，同时备份它们的存档，并在游戏停止运行时告诉你。

> 本文件是本分支的简体中文 README；英文原文见上游仓库 [davdxpx/peanuts-native-builder](https://github.com/davdxpx/peanuts-native-builder)。本分支在上游基础上加入了简体中文 / English 双语层，并附带几处本地增强，详见下一节。

## 简体中文 / English

本分支在官方界面上增加了**简体中文 / English 双语层**：

- 默认跟随系统语言；系统语言为中文时显示简体中文，其他语言回退英文；
- 可在 **设置 › 外观 › 语言** 中实时切换 **跟随系统 / 简体中文 / English**，无需重启；
- 语言选择保存在构建器的设置文件中（`lang` 字段）；
- 未翻译或未匹配的文本会原样回退英文，不影响构建功能；
- 适配中文路径：Windows 版内置的 `nximport_cli.exe` 使用 UTF-8 活动代码页，中文目录和文件名可直接用于导入、构建与导出；
- 本分支相对上游的改动清单与上游 issue 对照见 [LOCAL_CHANGES.md](LOCAL_CHANGES.md)，合并上游新版本时用它逐项核对；
- 上游 `gui/qml/` 保持原样，本地化由工具生成到 `gui/qml-zh/` 后参与编译，方便持续合并上游更新。

翻译文件、动态文案规则、更新流程与工具用法见 [l10n/README.md](l10n/README.md)。上游发布新版本后，合并并运行：

```sh
python3 -m tools.l10n.sync --add-missing --report
# 在 l10n/zh_CN.tsv 和 l10n/zh_CN.patterns.tsv 中补充/校对译文
python3 -m tools.l10n.sync --strict
```

## 本分支相对上游的改动

上游：[davdxpx/peanuts-native-builder](https://github.com/davdxpx/peanuts-native-builder)。本仓库在上游的基础上做了下面这些改动，逐条清单与上游 issue 对照在 [LOCAL_CHANGES.md](LOCAL_CHANGES.md)：

1. **全界面简体中文**：`l10n/zh_CN.tsv`（1167 条精确词条）与 `l10n/zh_CN.patterns.tsv`（355 条动态文案规则）覆盖全部界面——构建与构建步骤、库与详情、设备与存档备份、游戏列表/构建套件/更新下载/测试报告、工具与设置、安装向导与确认框。默认跟随系统语言，可在 **设置 › 外观 › 语言** 实时切换，未匹配文本回退英文。
2. **游戏中文名 + 英文原名小字**：游戏列表、游戏详情、构建页主卡片、库卡片与库详情显示中文主名，下面一行小字给出英文原名（英文界面下原文相同就不显示第二行）。
3. **游戏名按 title ID 取**：`.nup`、转储文件夹、已建好的包自己的名字可能是韩版或日版标题（如 `13기병방위권`），界面改为按 title ID 从 `gui/qml/GameNames.js`（281 条，与 Peanuts Native 中文版的游戏清单同源）取官方英文名，再由词条表译成中文——于是显示为「十三机兵防卫圈 / 13 Sentinels: Aegis Rim (Asia)」而不是文件名。
4. **安装中文版 Peanuts Native**：安装向导与设备卡片装的是 [Peanuts Native 中文版](https://github.com/pisce188/peanuts-native-CN) 的 APK（版本与 SHA-256 写死在 `crates/devices/src/setup.rs` 的 `CN_APK_VERSION` / `CN_APK_SHA256`，装前各自校验一次）。中文版用本仓库自己的密钥签名，与官方包无法互相覆盖，所以从官方版切换时会先照常更新、被系统以「签名不同」拒绝后再询问一次：同意则自动把设备上该应用的 `Android/data` 备份到电脑 → 卸载官方版 → 安装中文版 → 把备份放回设备。设备上版本更高的官方版只会提示，不会被动。
5. **复制失败的诊断**：库复制失败时直接显示真实错误，并把失败行追加写入数据目录的 `logs/library-copy.log`；构建页自动复制失败的说明同样给出真实错误。
6. **四段 hotfix 版本号**：`.github/scripts/release_version.py` 支持 `主.次.修.热修`（本分支自己的发布用，如 `1.4.8.1`）。
7. **中文文档与截图**：本 README（其界面截图均为实际简体中文界面）、[l10n/README.md](l10n/README.md) 的翻译工具说明。
8. **本地发布说明**：发布由本仓库的 GitHub Actions 工作流产出，不含上游的更新签名私钥，因此发布资产中没有有效的 `release.json.sig`，应用内自动更新不可用，请手动下载替换。

## 下载

### 本分支（含简体中文）

本分支的 Windows 和 Linux 构建由 GitHub Actions 工作流 [Build Windows Standalone Builder](.github/workflows/build-windows.yml) 完成。当前版本发布在 **[本仓库 Releases](https://github.com/pisce188/peanuts-native-builder-CN/releases/latest)**，其中包含：

- `PeanutsBuilder-Windows-Portable-<版本>.zip`：Windows 免安装便携包
- `PeanutsBuilder-Setup-<版本>.exe`：Windows 安装版
- `PeanutsBuilder-Linux-x86_64-<版本>.AppImage`：Linux 单文件程序（`chmod +x` 后运行）
- `packer-<上游提交>.zip` / `packer-<上游提交>-linux-x86_64.zip`：Windows / Linux 打包器套件（一般无需手动下载，构建器会按提示获取）

也可以在 [Actions 页面](https://github.com/pisce188/peanuts-native-builder-CN/actions) 最近一次成功运行中下载 `windows-files`、`linux-files` 和 `release-<版本>` 产物。

构建产物为未签名文件；Windows SmartScreen 可能会提示，请选择「更多信息」→「仍要运行」。

### 上游官方发布

不使用中文界面时，也可以从 **[上游最新发布](https://github.com/davdxpx/peanuts-native-builder/releases/latest)** 下载官方英文版。按你的电脑选择文件：

| 文件 | 适用情况 |
|---|---|
| **Setup**（`.exe`） | 希望在 Windows 上安装。只为当前用户安装，无需管理员权限，带开始菜单项和桌面图标，并会自动保持更新。 |
| **Portable**（`.zip`） | 希望在 Windows 上免安装。解压到任意文件夹（也可以放在 U 盘）后运行 `PeanutsBuilder.exe`。它会在该文件夹内自行更新。 |
| **AppImage**（`.AppImage`） | 使用 Linux。给文件添加执行权限（在属性中设置，或执行 `chmod +x`）后运行：无需安装、无需 root。它会在所在位置自行更新，并询问一次是否加入应用菜单。 |

通用说明：

- **系统要求**：64 位 Windows 10 或 11；或 64 位 x86 Linux，glibc 2.35 或更新（Ubuntu 22.04、Debian 12、Fedora 36 及更新版本），X11 或 Wayland。下载包很小，只包含构建器、窗口和 adb。首次构建前，它会请求下载一次打包器套件（打包器、着色器转换器、Python 和 .NET），之后在构建某个游戏时下载该游戏的构建套件。**设置 › 配套套件** 会列出它们，并可移除不再需要的套件。
- **文件未签名**：如果 Windows 提示「Windows 已保护你的电脑」，请选择 **更多信息**，再选择 **仍要运行**。
- **Linux 上的 USB 需要 Android 的 udev 规则**：Debian/Ubuntu 安装 `android-sdk-platform-tools-common`，Arch 安装 `android-udev`。缺少时设备卡片会给出提示。Linux 上构建器的数据保存在 `~/.local/share/PeanutsNativeBuilder`，设置保存在 `~/.config/PeanutsNativeBuilder`。
- **请自备 `prod.keys` 和游戏转储**：构建器不包含任何密钥、固件或游戏文件，也绝不会下载这些内容。它只构建你自己从主机转储出的游戏。

## 功能

### 构建

<img src="docs/builder-building-zh-1.4.8.png" alt="构建中：左侧是游戏、进度与停止按钮，右侧是构建步骤" width="560">

<img src="docs/builder-done-zh-1.4.8.png" alt="构建完成：复制到已连接的设备、导出到文件夹或打开文件夹" width="560">

- **拖放游戏**：把 `.nsp`、`.xci`、`.nsz`、`.xcz` 或 `.nup` 文件，或者转储文件夹，拖到窗口上。
- **构建前先确认**：显示游戏图片、版本和 DLC，是否支持该版本，以及空间是否充足。
- **缺少的更新**：版本不受支持时，构建页面会指出需要的更新，并在游戏旁边、监视的文件夹或库中查找它。**添加更新或 DLC** 可以手动添加。
- **连续构建多个游戏**：一次拖入五个游戏或整个文件夹，它们会在 **任务** 中依次构建。即使重启，任务列表仍会保留。
- **库**：列出你构建过的每个包，以及它是用什么构建的、是否已过期。可在卡片上复制、导出或重新构建。

### 仅能在设备上构建的游戏

部分游戏有一步只能在 Android 设备上的 Peanuts Native 应用内完成。当前 Windows 版打包器不会在电脑上执行这些步骤，因此这些游戏在 Windows 上会显示 **「此游戏必须在设备上构建」**，并且不提供「构建」按钮。典型情况包括：

- 着色器位于 Unreal 着色器包中（profile 的 `shader_map.tsv` 使用 `/ue_shaders/`），需要设备上的游戏代码解码，例如 **TRIANGLE STRATEGY**（`0100CC80140F8000`，Unreal Engine 4.27）；
- 需要在运行时捕获 GLSLC 着色器（profile 使用 `/glslc_capture/`）。

这不是中文路径、汉化或本分支引入的问题，而是上游「必须在设备上完成」步骤的 Windows 限制。处理方式：

1. 按构建器提示把游戏文件复制到 Android 设备；
2. 在设备上的 Peanuts Native 应用里选择该游戏，使用应用内的 **「构建」**。

如果已经准备好解码后的文件，也可以在启动构建器前设置 `DM_UE_SHADERS`（指向包含 `*.ushaderbytecode` 文件的目录）或 `DM_GLSLC_CAPTURE`（指向 GLSLC 捕获文件目录），上游打包脚本会跳过对应的设备步骤；普通用户无需这样做。

### 设备

<img src="docs/builder-devices-zh-1.4.8.png" alt="设备页面：通过 Wi-Fi 连接的掌机及其游戏状态" width="560">

- **认识每台设备**：插入手机或掌机，或通过 Wi-Fi 配对。对设备上的每个游戏，都能看到它已就绪、有更新在等待还是需要构建，即使设备已拔下也能查看。
- **一键更新到最新**：一个按钮即可规划要构建和复制的内容、哪些放得下以及需要多久。每个游戏只构建一次，再复制到所有需要的设备。
- **可断点续传的复制**：只发送发生变化的部分，拔掉数据线也不怕，不会留下复制了一半的游戏。
- **设备端联动**：设备插入期间，其上的 Peanuts Native 可以显示电脑正在为它做什么，并在应用支持后一键从电脑获取游戏。

<img src="docs/builder-copying-zh-1.4.8.png" alt="构建页：正在把游戏复制到掌机，显示速度与剩余时间" width="560">

### 游戏

<img src="docs/builder-games-zh-1.4.8.png" alt="游戏页面：支持的游戏、测试情况、构建套件与游戏详情" width="560">

- **287 个游戏的清单**：按名称或 Title ID 查找，分成 **所有游戏 / 我的游戏 / 更新**，可以检查套件更新或导入套件。
- **构建套件带版本**：每个游戏有哪些版本的构建套件、改了什么、谁做的、签名来源，可以获取套件、查看更新内容，也可以退回旧版本（构建会一直使用选中的版本，直到你更新）。
- **测试情况**：按 GPU 与驱动显示玩家提交的测试结果（已游玩 / 实验性 / 未测试），**按游戏版本的测试**可以展开看具体报告。
- **仅能在设备上构建的游戏**会在列表与详情里标注出来。

### 存档与初始化

- **备份**：每次设备连接时，以及设备上的游戏关闭后，发生变化的存档都会备份到电脑上。
- **恢复**：还原较早的存档，或把存档带到另一台设备。设备自己的存档会先被备份。
- **在另一台设备上继续**：在 Thor 上玩过、现在插上了 Pixel？构建器会提示把较新的存档放到 Pixel 上；如果两边都发生了变化，它会询问使用哪一份。
- **初始化新设备**：插入设备后点击 **设置**：它会安装 Peanuts Native（本分支装的是 [中文版](https://github.com/pisce188/peanuts-native-CN/releases/latest)），再复制放得下的游戏和你的存档。**Like my Thor** 会带上你在另一台设备上最近玩过的游戏。

### 出问题时

- **问题报告**：游戏停止运行后，下次插入设备时构建器会获取它的日志。**生成报告** 会把日志、设备信息、应用和包放进同一个文件夹，并隐去你的文件夹名称和序列号。
- **实时日志**：实时查看 Peanuts Native 及其游戏在设备上写入的内容。

### 监视的文件夹

添加你的「下载」文件夹或任意其他文件夹。当库中某个游戏的更新或 DLC 出现在其中时，构建器会提示构建它，并复制到所有拥有该游戏的设备。新游戏则会出现 **构建** 提示。

### 设置

<img src="docs/builder-settings-zh-1.4.8.png" alt="设置页面：外观（语言、主题、动效）、设备、存档、更新与关于" width="560">

- **外观**：语言（跟随系统 / 简体中文 / English）、主题、动效。
- **设备**：设备连接时面板显示什么、连接时是否备份存档、是否显示设备的实时日志。
- **存档**：在这台电脑上备份存档、保留策略，以及是否在多设备之间询问使用哪份存档。
- **更新**：检查更新，以及启动时要不要每天最多检查一次（只访问 GitHub，不发送任何数据）。
- **关于**：构建器版本、应用与套件的来源说明。

## 工作原理

电脑是工作台：游戏文件、`prod.keys`、构建出的包和存档备份都保存在电脑上，构建也在电脑上完成。
设备是主机：只保留它要玩的游戏、这些游戏的包和存档。

- 构建器只与 adb 服务器和应用自带的控制接口通信。只有在没有运行 adb 服务器时它才会启动一个，并且从不主动停止已有服务器。
- 未经询问，它不会删除设备上的任何内容；询问时会列出文件及其大小。
- 它不会在设备上的游戏正在运行时操作该设备。
- 手机上装的是官方版 Peanuts Native（另一把密钥签名，无法原地更新）时，卡片上点「更新 Peanuts Native」会先尝试更新，被系统以「签名不同」拒绝后弹一次确认：同意后先自动把设备上 `Android/data` 里该应用的存档和包备份到电脑，再卸载官方版、安装中文版，最后把备份放回设备；不同意则什么都不做。`prod.keys`、固件字体和应用设置存在应用内部，卸载会一起清掉，装好后要在应用里重新选一次。设备上的版本比中文版更高时不会改动，只提示。

## 开发

构建器是一个 Rust 程序，窗口使用 Qt Quick（见 [docs/plan/rust.md](docs/plan/rust.md)）。Cargo workspace 位于仓库根目录，`crates/` 下每个 crate 负责一项工作：

| 路径 | 作用 |
|---|---|
| `crates/base` | 数据文件夹、版本、设置和构建器保存的文件。 |
| `crates/adb` | adb 服务器协议和应用的控制接口。 |
| `crates/devices` | 设备、复制、存档、问题报告、新设备设置和电脑联动。 |
| `crates/kits` | 打包器套件和构建套件。 |
| `crates/build` | 读取游戏文件、通过打包器套件构建、监视文件夹。 |
| `crates/app` | 程序主体：通过 cxx-qt 驱动 `gui/qml-zh` 中的窗口。 |
| `gui/qml/` | 上游窗口 QML 原件（本地化时保持不改）。`Look.qml` 定义配色、字体和动效。 |
| `gui/qml-zh/` | 由本地化工具生成的简体中文覆盖层 QML 树，构建实际使用。 |
| `l10n/` | 中英词条表、动态文案规则、回归用例与本地化说明。 |
| `tools/l10n/` | 生成、校验、补词条和扫描候选文案的 Python 工具。 |
| `tests/` | `.github/scripts` 中发布脚本的测试。 |
| `installer/` | Windows 安装程序（Inno Setup）和 Linux AppImage 的菜单项。 |

安装 Rust stable（[rustup](https://rustup.rs)）和 Qt 6（`qmake` 在 PATH 中）后，可在 Windows 或 Linux 上构建（Debian/Ubuntu 还需要 `libgl1-mesa-dev`、`libxkbcommon-dev`、`libfontconfig1-dev`）：

```sh
cargo build
cargo test
cargo fmt --all --check
cargo clippy --all-targets -- -D warnings
```

本地化工具需要 Python 3.9+，只用标准库：

```sh
python3 -m unittest discover -s tools/l10n/tests -t . -v
python3 -m tools.l10n.sync --check --strict
python3 -m tools.l10n.sync --add-missing --report   # 合并上游后补充新词条
```

注意：

- 构建时 `crates/app/build.rs` 读取的是 `gui/qml-zh/`，而不是上游 `gui/qml/`。合并上游修改到 `gui/qml/` 后，必须运行 `python3 -m tools.l10n.sync` 重新生成覆盖层；
- `base` 和 `devices` 的测试会读取 1.2 Python 版构建器写出的文件，保存在各自的 `tests/fixtures/` 中；
- 若上游改动了 `Main.qml`、`SettingsPage.qml` 或 `BuildPage.qml` 中被锚点补丁定位的几行，`sync` 会报错并指出位置，按报错更新 `tools/l10n/sync.py` 中的 `PATCHES` 即可。

## 路线图

后续计划见 [docs/plan](docs/plan/README.md)。

## 隐私

构建器不会向任何地方发送关于你、你的电脑或你的游戏的信息。它只会连接：

- **GitHub**：启动时每天最多检查一次新版本（**设置 › 更新 › 启动时检查更新** 可以关闭），以及在你点击 **检查更新** 时检查；下载你选择安装的更新；在你允许下载套件后获取打包器套件和游戏的构建套件（**设置 › 配套套件**）；以及在你设置设备时下载官方 Peanuts Native 应用。这些都是普通下载：不需要账号，也不会发送你的任何数据。
- **你的设备**：通过这台电脑上的 adb。

问题报告只会写入你电脑上的文件夹供你查看，构建器绝不会发送它。

## 代码签名

本分支没有配置代码签名，从 Actions 构建的产物均未签名，Windows SmartScreen 可能会提示「Windows 已保护你的电脑」，请选择「更多信息」→「仍要运行」。

上游的签名安排：待项目被 [SignPath Foundation](https://signpath.org) 的开源项目免费代码签名计划接受后，上游自己的发布文件将通过该计划签名；在此之前均未签名。已签署的发布文件会注明：free code signing provided by [SignPath.io](https://signpath.io), certificate by [SignPath Foundation](https://signpath.org)。

- **签名对象（上游）**：`PeanutsBuilder.exe`、安装程序及其卸载程序，由 GitHub Actions 在 GitHub 托管运行器上从上游仓库构建（[build-windows.yml](.github/workflows/build-windows.yml)）。随构建器一同分发的其他项目文件（Qt、adb、Visual C++ 运行时、Peanuts Native 的导入器）不由该项目签名。
- **提交者与审核者（上游）**：[davdxpx](https://github.com/davdxpx)。其他人的改动以 pull request 形式提交，审核通过后才会合并。
- **审批者（上游）**：[davdxpx](https://github.com/davdxpx) 审批每一次签名请求。
- 构建器用来自动更新的数据（`release.json`、`packers.json`）带有项目自己的签名，由维护者的电脑生成，并由构建器校验（见 [docs/specs/signing.md](docs/specs/signing.md)）。

## 致谢与许可

- 窗口使用 [Qt](https://www.qt.io) 6（LGPL-3.0），并通过 [CXX-Qt](https://github.com/KDAB/cxx-qt) 由 Rust 驱动。
- 图标和花生形象来自 [Peanuts Native](https://github.com/igawa6/peanuts-native)。
- 版权所有 (C) 2026 davdxpx。构建器以 [GNU 通用公共许可证 v3.0](LICENSE)（GPL-3.0-only）发布。1.4.3 及之前的版本以 MIT 许可证发布；由 Alliance-Sky 最早编写的部分保留其 MIT 声明（见 [NOTICE](NOTICE)）。
- 本分支的简体中文覆盖层、翻译词条和 `tools/l10n` 工具同样按 GPL-3.0-only 发布，版权归各自作者所有。

与 Nintendo 无关。
