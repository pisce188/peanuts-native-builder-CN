# 本地改动清单（相对上游）

本文件记录本分支 `pisce188/peanuts-native-builder-CN` 相对上游 `davdxpx/peanuts-native-builder` 的有意改动，供上游发布新版本后逐项核对。

- 上游基线：`95cd3bc`（Builder 1.4.6，基于 Peanuts Native 0.2.2.1 / `b208b0cc`）
- 最近核对日期：2026-12-20
- 本地发布：见 [本仓库 Releases](https://github.com/pisce188/peanuts-native-builder-CN/releases)
- 原则：上游已实现同等修复的，删除对应的本地补丁；本地化层作为分支核心长期保留。
- 版本号：本地小修复使用第四段 hotfix（`1.4.6.1`、`1.4.6.2`……）；上游发布新版本时，以合并后的上游 `VERSION` 为准。

## 1. 简体中文 / English 双语层（长期保留）

- QML 翻译覆盖层与生成工具：`tools/l10n/`、`l10n/`（`zh_CN.tsv`、`zh_CN.patterns.tsv`、回归测试）、生成的 `gui/qml-zh/`。
- 构建期编译生成的 QML 树：`crates/app/build.rs` 从 `gui/qml-zh/` 而不是 `gui/qml/` 打包资源。
- 语言偏好：设置字段 `lang`（`system` / `zh_CN` / `en`）及界面入口「设置 › 外观 › 语言」；相关改动在 `crates/base/src/records.rs`、`crates/app/src/window.rs`。
- 动态文案补全：`crates/build/src/build.rs` 的构建步骤与问题提示、着色器进度计数等已加入 `zh_CN.tsv` / `zh_CN.patterns.tsv` 与回归用例。
- 本地化工具和测试：`tools/l10n/tests/`、`.github/workflows/build-windows.yml` 中的 l10n 检查步骤。
- 中文 README：`README.md`（665646f）和 `l10n/README.md`。
- 相关本地提交：`a23438d`、`eda9450`、`cae29bb`、`3454d8e`、`3eeb184`、`13bd521`、`665646f`。

## 2. 中文路径支持

- Windows 版 `nximport_cli.exe` 嵌入 UTF-8 活动代码页清单：新增 `tools/windows/nximport_cli_utf8.manifest`，在 `.github/workflows/build-windows.yml` 中通过 RC 资源编译进导入器，并增加非 ASCII 路径输出检查。提交：`bd18576`、`02726da`。
- 下载打包器套件后仍优先使用程序自带的 `tools/nximport_cli.exe`，避免套件内未打补丁的导入器让中文路径 probe 再次失败；套装内副本只作为回退。提交：`690aff8`。
- 涉及文件：`tools/windows/nximport_cli_utf8.manifest`、`.github/workflows/build-windows.yml`、`crates/app/src/window.rs`。

## 3. 上游缺陷的本地修复

### 3.1 Library 的 pack 路径读取错误

- 改动：`copy_to_phone`、`export_to`、`show_folder` 改从 `r.pack` 读取路径，不再错误地读取 `extra` 中不存在的 `"pack"` 字段。
- 文件：`crates/app/src/window.rs`。
- 提交：`be0d82f`（`d9b7163` 仅为格式修正）。
- 上游：issue [#78](https://github.com/davdxpx/peanuts-native-builder/issues/78)。

### 3.2 大于 4 GiB 的文件无法完成复制校验

- 改动：`Stat.size` 改为 `u64`；在设备提供 `stat_v2` / `ls_v2` 特性时使用 sync v2 的 `LST2` / `LIS2` 读取 64 位大小，并保留旧 `STAT` / `LIST` 回退；同步更新续传判断、校验与测试用的 fake server。
- 文件：`crates/adb/src/sync.rs`、`crates/adb/src/fake.rs`、`crates/adb/tests/adb.rs`、`crates/devices/src/transfers.rs`、`crates/devices/src/reports.rs`、`crates/devices/tests/transfers.rs`。
- 提交：`60927a4`。
- 上游：issue [#80](https://github.com/davdxpx/peanuts-native-builder/issues/80)。

### 3.3 复制失败的诊断信息（本地增强）

- 改动：Library 复制 `CopyError::Other` 的提示直接显示真实错误；失败行追加写入 `%LOCALAPPDATA%` 数据目录下的 `logs/library-copy.log`；构建页自动复制失败的说明同样显示真实错误。
- 文件：`crates/app/src/window.rs`、`crates/build/src/builder.rs`。
- 提交：`ab2ad7a`。
- 上游：暂无对应 issue；若上游后续提供等价实现，可评估删除。

## 4. 文档、发布与其它

- `README.md`：说明 Windows 上仅能在设备上构建的游戏（Unreal 着色器 / GLSLC 捕获类），并将下载入口指向本仓库 Releases（`b7e0360`）。
- `README.md` 的界面截图使用简体中文界面（本地化后重新截取）。
- 本仓库 Releases 的 Windows / Linux 包由 GitHub Actions 构建，文件未签名；发布资产不包含有效的 `release.json.sig`（本分支没有上游的更新签名私钥）。
- 辅助分支 `issue-attachments` 存放提给上游 issue 的截图；它不是源码分支，不参与构建。
- `.gitignore` 增加 `l10n/report/`（本地化报告输出）。
- 版本号规则：`VERSION` 使用四段本地 hotfix 版本（当前 `1.4.6.1`），`.github/scripts/release_version.py` 支持 `MAJOR.MINOR.PATCH.HOTFIX`；三段的 VERSION 仍按上游规则进入下一个 PATCH。
- Linux 打包环境：micromamba `2.10.0-0` 的官方资产在 2026-12-18 被重新上传，`.github/scripts/linux_packer.sh` 的固定 SHA-256 已更新为官方当前摘要（上游脚本仍保留旧摘要时 Linux 构建会失败）；上游同步更新后可删除此差异。

## 5. 上游 issue 对照

| Issue | 内容 | 本地状态 | 上游是否已实现（合并新 tag 时填写） |
|---|---|---|---|
| [#77](https://github.com/davdxpx/peanuts-native-builder/issues/77) | 便携版退出后 adb server 仍占用目录 | 本地未改 | ☐ 待核对 |
| [#78](https://github.com/davdxpx/peanuts-native-builder/issues/78) | Library 三处读取了错误的 pack 路径 | 本地已修（`be0d82f`） | ☐ 待核对 |
| [#79](https://github.com/davdxpx/peanuts-native-builder/issues/79) | Library「磁盘占用」未计入目录外 `.nup` | 本地未改 | ☐ 待核对 |
| [#80](https://github.com/davdxpx/peanuts-native-builder/issues/80) | ADB sync 32 位大小导致 >4 GiB 文件校验失败 | 本地已修（`60927a4`） | ☐ 待核对 |

截至 2026-12-18，以上 issue 均为 OPEN。

## 6. 合并上游新 tag 的核对流程

1. 记录新的上游 tag / commit，更新本文件顶部的基线 commit；运行 `git diff <旧上游基线>..<新上游基线>` 看上游改动。
2. 逐项核对第 3、4 节：上游是否已经实现；若已实现，合并后删除对应本地补丁，并保留测试。
3. 重点核对第 5 节的 issue 对照表，把「上游是否已实现」打勾并记录上游 commit/PR。
4. 合并 QML 上游改动后重新运行 `python3 -m tools.l10n.sync`（以及 `--strict`）；不要手改 `gui/qml-zh/`。
5. 运行本地化、Rust 与发布脚本相关测试，再更新本文件的核对日期。
