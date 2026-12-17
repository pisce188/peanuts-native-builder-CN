# Peanuts Native Builder 简体中文 / English 双语层

本目录是 [peanuts-native-builder](https://github.com/davdxpx/peanuts-native-builder) 的简体中文覆盖层及其维护工具。目标是：

- 不修改上游 `gui/qml/` 里的任何源码，上游更新只合并原始文件；
- 运行时跟随系统语言或按设置切换 `跟随系统 / 简体中文 / English`；
- 上游发布新版本后，用工具重新生成覆盖层、列出新增词条，快速补齐翻译。

英文原文始终是查找键：没有翻译或规则匹配的文本会原样显示英文，不会出现空白或报错。

## 运行时结构

```
gui/qml/                 上游 QML（保持原样）
gui/qml-zh/              由工具生成的本地化 QML 树，已提交，供 cargo 构建使用
  Tr.qml                 翻译函数 Tr.t(...)（qmldir 中的 singleton）
  ZhDict.qml             由 TSV 生成的词典与动态规则（不要手改）
  qmldir                 上游 qmldir + Tr / ZhDict 两个 singleton

l10n/
  zh_CN.tsv              精确词条：英文原文 <TAB> 中文
  zh_CN.patterns.tsv     动态句子规则：正则 <TAB> 替换文本
  patterns_test.tsv      动态规则的回归用例
  ignore.txt             已确认不需翻译的 QML 候选文字（字体名、文件过滤器等）
tools/l10n/
  qml.py                 QML 扫描、显示属性识别、Tr.t(...) 包装、词条抽取
  dict.py                TSV 解析/校验、ZhDict.qml 生成、Python 侧翻译模拟
  sync.py                生成 gui/qml-zh、补词条、报告、校验
  scan.py                扫描 Rust 字符串候选（仅用于生成审阅清单）
  tests/                 工具单元测试
```

构建时 `crates/app/build.rs` 读取 `gui/qml-zh` 并把整个目录编进 Qt 资源（`qrc:/qml/`）。
`crates/app/src/window.rs` 与 `crates/base/src/records.rs` 增加了 `lang` 设置字段（取值
`system` / `zh_CN` / `en`）。`SettingsPage.qml` 的「外观」卡片里插入了语言选择行。

### 翻译是怎么接进去的

QML 中的短文本组件 `Words` 是几乎所有可见文字的最终出口。生成器对 `gui/qml-zh/` 自动做这些包装：

- `Words`、`Section`、`Chip` 的 `text`；`Window`/`FileDialog`/`FolderDialog` 的 `title`；
  `Field.hint`、`TextField.placeholderText`、`ToolTip.text`、`Accessible.name`；
- `Push`、`Setting`、`Toggle`、`Notice`、`Choice` 等组件内部最终都画到 `Words`，因此
  页面里的 `title:` / `value:` / `text:` 等属性无需逐个改；
- 生成器还会扫描这些组件的入参文字（含 `choices` 数组标签），把它们收进词条表；
- 少数无法在调用处包装的地方由 `tools/l10n/sync.py` 里的 **anchored patches** 处理：
  `Main.qml` 的 toast 赋值、`SettingsPage.qml` 的语言选择行、`BuildPage.qml` 的高级选项标签。
  上游改了这些位置时，工具会报错并指出文件，按报错更新 patch 即可；不会静默失效。

`Tr.t(source)` 在 `language == "zh_CN"` 时：先查精确词条，再按顺序跑 `patterns`。
规则匹配成功后，替换文本里的 `$1`、`$2` 会引用捕获组，**捕获组里的英文还会递归地再走
一遍词条/规则**（最多两层），所以 `"Failed: ..."` 之类带动态原因的句子可以由子规则
拼出中文。`$$` 表示字面 `$`。规则只在源语言是英文时生效，中文翻译结果不会被再次改写。

## 工具用法

需要 Python 3.9+，只用标准库，在仓库根目录运行：

```sh
python3 -m tools.l10n.sync                 # 重新生成 gui/qml-zh 并打印统计
python3 -m tools.l10n.sync --check         # 只检查生成树是否与工具输出一致（CI 可用）
python3 -m tools.l10n.sync --check --strict # 再要求所有 QML UI 词条都有中文
python3 -m tools.l10n.sync --add-missing   # 把新增的 QML 词条以空译文追加到 zh_CN.tsv
python3 -m tools.l10n.sync --report        # 在 l10n/report/ 写未翻译/动态表达式/候选清单
python3 -m unittest discover -s tools/l10n/tests -t . -v
```

`--report` 会写：

- `missing-static.txt`：QML 中确定需要翻译但还没有译文的词条；
- `dynamic-expressions.tsv`：所有动态表达式、所在文件/行号和属性，写新规则时查这个；
- `untranslated-candidates.txt`：按启发式抓到的 QML 候选英文（已排除 `ignore.txt`）；
- `untranslated-rust.txt`：Rust 源码中像用户文案的字符串候选（含大量内部文案，是审阅清单，不是错误清单）。

`sync` 每次运行都会校验 `patterns_test.tsv`，规则写错、捕获组引用越界或译文回归会直接失败。

## 上游更新后的流程

```sh
git remote add upstream https://github.com/davdxpx/peanuts-native-builder.git
git fetch upstream
git merge upstream/main

# 1. 重新生成，并生成新增词条与报告
python3 -m tools.l10n.sync --add-missing --report

# 2. 编辑 l10n/zh_CN.tsv：在「新增词条（等待翻译）」下面补中文
#    需要时在 l10n/zh_CN.patterns.tsv 加动态规则；用 patterns_test.tsv 固化行为
#    （动态表达式看 l10n/report/dynamic-expressions.tsv；Rust 文案看 untranslated-rust.txt）

# 3. 校验并提交（gui/qml-zh 也要一起提交）
python3 -m tools.l10n.sync --strict
python3 -m unittest discover -s tools/l10n/tests -t . -v
cargo build
```

若 `sync` 报 `patch anchor ... matched N times`，说明上游改了 `Main.qml`、`SettingsPage.qml`
或 `BuildPage.qml` 中被锚定的几行。按报错里的文件名和说明，在 `tools/l10n/sync.py` 的
`PATCHES` 常量里更新旧/新文本，再运行 `sync --check --strict`。

如果上游修改了 `gui/qml` 中已有英文词条的措辞，旧词条会变成孤立项，新措辞会出现在
`missing-static.txt` / 报告里；把旧译文移到新键下即可（工具不会自动猜测对应关系）。
动态规则里写死的英文句子若被上游改掉，旧规则会失效但不报错，建议在功能变化后跑一次
`--report`，对照 `dynamic-expressions.tsv` 检查。

## TSV 格式

### `l10n/zh_CN.tsv`（精确匹配）

```
# 注释
Settings<TAB>设置
Settings › About phone<TAB>设置 › 关于手机
```

- 每行必须恰好两列，以 UTF-8 保存；空行和 `#` 开头的行忽略。
- 英文原文是运行时键，必须与 QML 中最终显示的英文**逐字符一致**（包括标点、首尾空格）。
- 同一英文键只能出现一次，冲突时 `sync` 会报错。
- 英文键中若要换行/制表符，目前不支持（UI 文案基本不包含）。

### `l10n/zh_CN.patterns.tsv`（动态句子）

```
# 正则源码<TAB>中文替换文本
^Downloading builder (.*)$<TAB>正在下载构建器 $1
^Add it with Add update or DLC\.$<TAB>...
```

- 正则按源码用 `new RegExp(source, "g")` 编译；规则按文件顺序匹配，**第一条匹配生效**。
- 建议用 `^...$` 锚定整句，避免误伤用户数据或日志；正则要同时能被 Python `re` 编译（工具校验用）。
- 替换文本用 `$1`、`$2`… 引用捕获组，`$$` 表示字面 `$`；其他孤立的 `$` 会被工具拒绝。
- 捕获组内容会递归翻译，可用于在句子里嵌入设备名、错误消息、位置短语等。递归有深度上限且捕获组等于整串时不再递归，避免自循环。
- 不要捕获后把 `$1` 再整段手动拼成英文；中文语序可在替换文本里任意重排占位符。

### `l10n/patterns_test.tsv`

每行 `英文渲染结果<TAB>期望输出`，`sync` 会自动跑这些用例；改完规则必须全部通过。

### `l10n/ignore.txt`

已审阅、确认不需要翻译的 QML 候选键（字体名、尚未接入翻译的 `nameFilters` 文本等）。
一行一个；修改后重新 `sync --report` 即可从候选报告消失。

## 已知范围与限制

- **QML 界面文案**：工具栏、按钮、标题、说明、设置项、错误/状态模板等由生成器自动包装，当前全部静态词条与候选均有译文。
- **Rust 后端动态文案**：界面上的进度、toast、设备/存档/任务/问题说明等由 Rust 生成，经 `Words` 进入 `Tr.t`。
  仓库带入了一批由候选清单批量翻译产生的精确词条与 `format!` 模式（见 `zh_CN.tsv` 后半段和
  `zh_CN.patterns.tsv` 后半段的自动规则注释），它们覆盖了常见状态；翻译是按语境可能不够自然，
  欢迎直接在 TSV 中改写并加测试用例。没有匹配的英文会回退显示英文。
- **原生文件对话框的 `nameFilters`**（例如 `Game files (*.nsp ...)`）没有包装，中文界面下过滤器名称仍是英文；
  这些字符串目前在 `ignore.txt` 中，不影响功能。
- **原生文件对话框标题 / 窗口标题** 已包装；Windows 原生 chrome 由系统绘制。
- **界面无障碍名称** 大部分随 `Accessible.name` 包装；`Setting` 等组件的组合无障碍文本可能仍含英文，
  不影响可见界面。
- **动态文案翻译要谨慎**：匹配规则作用于 `Words` 显示的全部文字，包括用户提供的游戏名、设备名。
  规则应尽量长且锚定整句，不要写 `^(.+)$` 这类宽泛规则；`patterns_test.tsv` 里保留了
  `Peanuts Native`、`AYN Thor` 等身份用例，新增规则后请确认不会误伤它们。
- 本覆盖层与翻译文本随上游同样以 GPL-3.0-only 发布；上游版权与许可信息见仓库根 `LICENSE`、`NOTICE`。
