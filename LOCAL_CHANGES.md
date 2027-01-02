# 本地改动清单（相对上游）

本文件记录本分支 `pisce188/peanuts-native-builder-CN` 相对上游 `davdxpx/peanuts-native-builder` 的有意改动，供上游发布新版本后逐项核对。

- 上游基线：`64a04e4`（Builder 1.4.9，基于 Peanuts Native 0.2.3）
- 最近核对日期：2027-01-02
- 分支：`zh-1.4.9`（从上游 `v1.4.9` 合并出的汉化分支，继承 `zh-1.4.8` 的全部汉化成果）
- 本地发布：见 [本仓库 Releases](https://github.com/pisce188/peanuts-native-builder-CN/releases)
- 原则：上游已实现同等修复的，删除对应的本地补丁；本地化层作为分支核心长期保留。

## 1. 简体中文 / English 双语层（长期保留）

- QML 翻译覆盖层与生成工具：`tools/l10n/`、`l10n/`（`zh_CN.tsv`、`zh_CN.patterns.tsv`、回归测试）、生成的 `gui/qml-zh/`。
- 构建期编译生成的 QML 树：`crates/app/build.rs` 从 `gui/qml-zh/` 而不是 `gui/qml/` 打包资源。
- 语言偏好：设置字段 `lang`（`system` / `zh_CN` / `en`）及界面入口「设置 › 外观 › 语言」；相关改动在 `crates/base/src/records.rs`、`crates/app/src/window.rs`。
- 动态文案补全：`crates/build/src/build.rs` 的构建步骤与问题提示、着色器进度计数等已加入 `zh_CN.tsv` / `zh_CN.patterns.tsv` 与回归用例。
- 1.4.9 新增界面的中文覆盖：
  - 离开确认弹层（`Main.qml` 的关闭中表单，含复制/下载/删除/检查文件与「继续 …」按钮）、`LibraryPage.qml` 的「有更新的构建套件」提示（`N packs have a newer build kit`、`… and N more. Nothing is built by itself.`）、`SettingsPage.qml` 的「为每个游戏建立子文件夹」两项说明、设备存储的 `Internal storage` / `SD card` / `SD card (…)`、以及 `Clear search`、`Looking`、`Making report`、`Exporting pack`、`Looking for updates`、`Close anyway` 等按钮与状态文字。
  - `tools/l10n/sync.py` 的 `Main.qml` 离开确认补丁锚点随 1.4.9 新分支重写（旧版 1.4.9 增加了「正在复制/下载/删除/检查文件」等分支）。
- 1.4.8 新增界面的中文覆盖：
  - 新 QML 页面与弹层：`GameDetails.qml`、`KitDownloads.qml`、`ReportSheet.qml`、`SessionCardSheet.qml`、`SessionsSection.qml`、`TestsSheet.qml`；
  - Games 页的套件版本/更新/下载、测试报告（`crates/app/src/games.rs`、`crates/kits/src/tested.rs`）、套件源与信任状态（`crates/app/src/window.rs`、`crates/kits/src/pnk_feed.rs`、`crates/kits/src/trust.rs`）；
  - 设备会话卡片与帧率统计（`crates/devices/src/sessions.rs`）、套件准备的报错（`crates/app/src/prepare.rs`）、新增的构建问题提示（`crates/build/src/build.rs`）。
- 游戏中文名：Games、库与设备页显示的游戏名取自 `peanuts-native-CN` 的 `release/zh-names.tsv`（与 `release/games.tsv` 的英文名对应，279 条），作为精确词条加在 `l10n/zh_CN.tsv` 末尾；`l10n/patterns_test.tsv` 的两个样例随之改成译名。1.4.9 的套件清单（`peanuts-kits` 的 `feed.json`）已扩到 514 个游戏，`gui/qml/GameNames.js` 与 `l10n/zh_CN.tsv` 补上新增 233 个游戏的中文名（港任官方 → jump → 民间，用户逐条选定），其中 `Unpacking` 与界面词条「解包中」同名，改由 `GameNames.js` 的 `ownNames` + `GameName.qml` 的 `own` 直接给中文。
- 游戏名的英文对照小字：新组件 `gui/qml/GameName.qml`（主行 `Words` 走 `Tr.t`，命名译文与原名不同时在下面用 12 px `Look.text2` 显示英文原名，英文界面下原文相同则不显示），用在 `GamesPage.qml` 的游戏行、`GameDetails.qml` 的标题、`LibraryPage.qml` 的卡片名、`LibraryDetails.qml` 的标题、`BuildPage.qml` 的主卡片名（这几处上游 QML 有改动，重生成 `gui/qml-zh` 时会带上）。窄窗口下以 `Setting` 单行显示的地方（库与设备页的列表行）仍是单行名字。
- 游戏名按 title ID 取：`gui/qml/GameNames.js`（由 `peanuts-native-CN` 的 `release/games.json` 生成的 title ID → 英文名，281 条）供 `GameName.qml` 使用——`.nup`、dump 文件夹、已建好的包自己的名字可能是韩版/日版标题（如 `13기병방위권`），`GameName` 改按 title ID 取清单里的英文名，再由 `l10n/zh_CN.tsv` 译成中文；`app` 取自各调用处（Games 页的 feed、构建页 `page.game.app`、库 `modelData.app`）。`l10n/ignore.txt` 加了 `GameNames.js`（import 字面量不算待译文字）。`crates/app/build.rs` 的 QML 资源打包扩展名加上 `js`（原先只编 `qml`、`svg` 与 `qmldir`），否则运行时 `GameNames.js: No such file or directory`。
- 本地化工具和测试：`tools/l10n/tests/`、`.github/workflows/build-windows.yml` 中的 l10n 检查步骤。
- 中文 README：`README.md`（665646f）和 `l10n/README.md`。
- 相关本地提交：`a23438d`、`eda9450`、`cae29bb`、`3454d8e`、`3eeb184`、`13bd521`、`665646f`。

## 2. 版本号规则（本地保留）

- `.github/scripts/release_version.py` 与 `tests/test_release_version.py` 支持四段 hotfix 版本（`1.4.8.1` 等）；当前 `VERSION` 为本地 hotfix `1.4.8.1`（上游基线仍是 `1.4.8`）。
- 本地 hotfix 版本号从 `1.4.8.1` 起。

## 3. 复制失败的诊断信息（本地增强）

- 改动：Library 复制 `CopyError::Other` 的提示直接显示真实错误；失败行追加写入 `%LOCALAPPDATA%` 数据目录下的 `logs/library-copy.log`；构建页自动复制失败的说明同样显示真实错误。
- 文件：`crates/app/src/window.rs`、`crates/build/src/builder.rs`。
- 提交：`ab2ad7a`（本分支为 `crates/app/src/window.rs` 冲突解决后的版本）。
- 上游：暂无对应 issue；若上游后续提供等价实现，可评估删除。

## 4. 文档、发布与其它

- `README.md`：说明 Windows 上仅能在设备上构建的游戏（Unreal 着色器 / GLSLC 捕获类），并将下载入口指向本仓库 Releases（`b7e0360`）。
- `README.md` 的界面截图使用简体中文界面，2026-12-26 用 1.4.8 重新截取（`docs/builder-*-zh-1.4.8.png`：库、构建中、构建完成、设备、复制中、游戏、设置），旧的 1.4.6.1 截图已删除；README 新增「本分支相对上游的改动」一节。
- 1.4.8 新增的套件源为签名源（`peanuts-kits`），本仓库不含上游的更新签名私钥；发布资产仍不包含有效的 `release.json.sig`。
- 辅助分支 `issue-attachments` 存放提给上游 issue 的截图；它不是源码分支，不参与构建。
- `.gitignore` 增加 `l10n/report/`（本地化报告输出）。

## 5. 安装中文版 Peanuts Native（长期保留）

- 改动：`crates/devices/src/setup.rs` 新增 `CN_REPO`、`CN_APK_VERSION`、`CN_APK_SHA256` 与 `cn_entry()`；`fetch_entry()` 直接返回 `cn_entry()`，即 `pisce188/peanuts-native-CN` 的 `PeanutsNative-<CN_APK_VERSION>.apk`（`v<CN_APK_VERSION>` 发布）。
- 原因：中文版用本仓库自己的密钥签名，与官方 `igawa6/peanuts-native` 的签名不同，无法与官方包互相覆盖；上游 `release.json`（由 davdxpx 的更新密钥签名）里写的 `peanuts_apk` 是官方包，安装到中文版设备上会被系统拒绝（`INSTALL_FAILED_UPDATE_INCOMPATIBLE`）。
- 校验：APK 的 SHA-256 固定为本文件的 `CN_APK_SHA256`，下载后由 `get_apk()` 与 `app_step()` 各校验一次，再交给 adb 安装；因此中文版发布仓库里的 APK 被替换也装不进来。升级中文版只需更新 `CN_APK_VERSION` 与 `CN_APK_SHA256` 两个常量。
- 提示：`setup::OTHER_KEY` 只说「签名不同，无法原地更新，什么都没改」，并提示用户自行卸载；`l10n/zh_CN.tsv` 有对应译文。
- 允许从官方版切换到中文版（弹一次确认，用户同意后自动完成）：
  - `crates/devices/src/setup.rs` 新增 `uninstall()`（`pm uninstall`；不用 `-k`：它保留的 package setting 仍带官方版签名，装中文版会在 `InstallPackageHelper` 的 `verifySignatures` 处被拒成 `INSTALL_FAILED_UPDATE_INCOMPATIBLE`，真机已复现）、`backup_app()`（把设备上 `Android/data/<包名>` 拉回 PC，跳过 `files/ctl/` 与 `files/temp/`——前者是应用每次启动都会重写的控制接口文件，后者是应用自己的临时目录 `GAME_TEMP`，里面有正在写的 `.parts.inflight` 分片，adb 打开会 Permission denied；adb 打不开的其它文件也只跳过、不中断整个替换）、`restore_app()`（装好中文版后把备份放回设备，目录与权限按 `saves` 的做法重建）、`replace_app()`（备份 → 卸载 → 安装 → 放回，顺序固定，备份失败则什么都不删）。**不靠版本号猜是不是中文版**：上游同样发过热修版（如官方 `0.2.2.2`），第四段号分不出两边；真正判据只有签名，所以流程是「先照常更新，被 `INSTALL_FAILED_UPDATE_INCOMPATIBLE` 拒绝后才询问」。`prod.keys`、固件字体与应用设置存在应用内部（`getFilesDir()`），卸载会清掉且 adb 取不回来，确认框里已明说，装好需在应用里重选。
  - `crates/app/src/window.rs` 的卡片「更新 Peanuts Native」与安装向导第 2 步（「该应用」）：先照常更新，若系统以「签名不同」拒绝（`Error::another_key()`）则弹一次询问（`ask_replace` → `backend.setup.replace` + `tools/l10n/qml/ReplaceSheet.qml`）；向导那一路同意后第 2 步直接转绿并接着走第 3 步，不用手动「重试」。手机上是「被 `pm uninstall -k` 留在设备上的残留」时（应用已不在、装中文版仍被拒），同样会弹出这个询问，同意即可清掉残留并装好；同意后自动备份到数据目录 `before-the-chinese-edition/<设备序列号>`，卸载官方版、安装中文版，再把备份放回设备；不同意则什么都不做。设备上的版本比中文版更高时不会改动，只在游戏行提示。
  - 弹层文案、按钮、备份/卸载进度与完成提示的中文覆盖在 `l10n/zh_CN.tsv` / `l10n/zh_CN.patterns.tsv` 与 `l10n/patterns_test.tsv`。
  - 测试：`crates/devices/tests/setup.rs` 新增 `the_official_app_is_backed_up_removed_and_the_chinese_edition_put_in_its_place`、`a_newer_official_app_is_left_as_it_is`、`a_phone_without_the_app_has_nothing_to_replace`、`a_file_adb_may_not_read_stays_out_of_the_copy_and_the_replace_goes_on`（真机上 adb 打不开的 `files/temp/...` 被跳过，替换照常完成）。
- 版本判定：`crates/app/src/window.rs` 里设备卡「更新 Peanuts Native」与游戏行的版本比较改用 `devices::setup::CN_APK_VERSION`（中文版版本），不再用 `builder.peanuts`（来自 `release.json` / 上游 `VERSION` / 套件包，是官方版版本号），否则装上 0.2.3.1 后每行都会显示「请先更新构建器」。设备上版本更高的官方版只会提示，不会被动。
- 保留：`apk_entry()` 及读取上游带签名 `release.json` 的逻辑（`UPSTREAM_REPO`、`LATEST`、`NO_APK`、`UNSIGNED`、`NOT_OURS`、`OTHER_RELEASE`）未删除，便于上游合并时核对；本分支不再走该路径。上游 `release.json` 里的 `peanuts_apk` 字段对本构建器不再起作用。
- 测试：`crates/devices/tests/setup.rs` 的 `the_app_it_installs_is_the_chinese_edition` 取代了上游的三个 `fetch_entry` 用例（签名校验与「旧 release.json 回放」用例随路径一起停用）。
- 设备要求：手机上若还装着官方 Peanuts Native，点卡片「更新 Peanuts Native」（会被拒绝一次）并在确认框里同意即可（自动备份 → 卸载 → 安装中文版 → 把存档和包放回设备）；安装套件的「设置设备」流程遇到官方版仍只会提示用户自行卸载。

## 5. 上游已实现、本地已删除的补丁

以下本地补丁在合并上游 1.4.7 / 1.4.8 后不再需要，已从本分支删除（保留记录便于追溯）：

- **中文路径支持**（原本地提交 `bd18576`、`02726da`）：上游 #88 已在 `.github/scripts/utf8_manifest.py` 中于构建期为 `nximport_cli.exe` 嵌入 UTF-8 活动代码页清单并自检；原优先使用内置导入器的补丁（`690aff8`）随之取消。
- **#77**（便携版退出后 adb server 占用目录）：上游 `82a5f6c`（v1.4.7）。
- **#78**（Library 读取错误的 pack 路径）：上游 `82f11a1`（v1.4.7）。
- **#79**（Library 分别显示 pack 与游戏文件大小）：上游 `68892d0`（v1.4.7）。
- **#80**（ADB sync 64 位大小，支持 >4 GiB 文件）：上游 `b7ed4b1`（v1.4.7）。
- **micromamba Linux SHA-256 更新**（原本地提交 `092122b`）：上游已同步同一值。

## 6. 上游 issue 对照

| Issue | 内容 | 上游状态 |
|---|---|---|
| [#77](https://github.com/davdxpx/peanuts-native-builder/issues/77) | 便携版退出后 adb server 仍占用目录 | ✅ 已修（v1.4.7，`82a5f6c`） |
| [#78](https://github.com/davdxpx/peanuts-native-builder/issues/78) | Library 三处读取了错误的 pack 路径 | ✅ 已修（v1.4.7，`82f11a1`） |
| [#79](https://github.com/davdxpx/peanuts-native-builder/issues/79) | Library「磁盘占用」未计入目录外 `.nup` | ✅ 已修（v1.4.7，`68892d0`） |
| [#80](https://github.com/davdxpx/peanuts-native-builder/issues/80) | ADB sync 32 位大小导致 >4 GiB 文件校验失败 | ✅ 已修（v1.4.7，`b7ed4b1`） |
| [#88](https://github.com/davdxpx/peanuts-native-builder/issues/88) | 文件名含 `™`、`é` 等字符时无法读取 | ✅ 已修（v1.4.8，`22fec8e`，含 Windows 导入器 UTF-8 清单） |

截至 2026-12-25，上述 issue 上游均已修复。

## 7. 合并上游新 tag 的核对流程

1. 记录新的上游 tag / commit，更新本文件顶部的基线 commit；运行 `git diff <旧上游基线>..<新上游基线>` 看上游改动。
2. 逐项核对第 3、5 节：上游是否已经实现；若已实现，合并后删除对应本地补丁，并保留测试。
3. 重点核对第 6 节的 issue 对照表，更新上游修复状态。
4. 合并 QML 上游改动后重新运行 `python3 -m tools.l10n.sync`（以及 `--strict`）；不要手改 `gui/qml-zh/`。
5. 运行本地化、Rust 与发布脚本相关测试，再更新本文件的核对日期。
