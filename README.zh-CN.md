# LLM Wiki for Codex

[English README](./README.md)

LLM Wiki for Codex 是一个本地 Codex skill，用来把零散资料整理成可长期积累的 Markdown / Obsidian 知识库。

它把原始 [ekadetov/llm-wiki](https://github.com/ekadetov/llm-wiki) 的思路从 Claude Code 插件形态适配为 Codex skill，并配套了一组确定性的本地脚本。核心约定很简单：

- 原始资料放在 `raw/`
- Codex 归纳、总结、交叉链接后的内容放在 `wiki/`
- `concepts` 和 `people` 是长期知识图谱骨架
- `sources`、`queries`、`deep-dives` 是支撑性材料
- lint 报告帮助知识库在增长后仍然可维护

这个仓库已经按开源发布场景整理，可直接用于本地 Codex 工作流，也方便别人 clone 后安装。

## 能做什么

### Wiki Lane：长期知识库

- 初始化统一结构的 wiki workspace
- 收录本地 Markdown、文本、CSV、JSON、HTML、PDF、URL、arXiv 链接和直接 PDF 链接
- 把不可变原始材料保存到 `raw/articles/` 和 `raw/attachments/`
- 引导 Codex 把原始资料编译成带 `[[wikilinks]]` 的概念页、人物页和来源摘要页
- 基于已有 wiki 回答问题，并把有价值的答案归档到 `wiki/queries/`
- 标记 raw manifest 已编译，并记录它产出了哪些 wiki 页面
- 检查死链、重复 slug、孤儿页、陈旧页、索引漂移、页面类型放错目录、source metadata 缺失、未编译 raw sources、deep dive 文件名规范等问题

### Deep-Dive Lane：论文/文章精读

- 把论文和文章读成专家级精读报告，而不是只改写摘要
- 精读报告统一保存到 `wiki/deep-dives/`
- 使用 `read_paper.py` 从 PDF 或 raw manifest 中抽取章节、Markdown 文本、指定页码和公式候选
- 解释文章故事线、方法、公式、实现细节、实验设计、证据链、容易误读的地方、局限和最终评价
- 默认使用用户的工作语言；只有用户明确要求双语时，才会生成中英双文件

### Obsidian 友好

- 使用 Obsidian 风格的 `[[wikilinks]]`
- 新建 wiki 时生成 `.obsidian/graph.json`
- 默认图谱视图聚焦核心知识图谱，隐藏 `queries`、`sources`、`deep-dives` 等支撑页
- 默认按页面类型给图谱节点上色：
  - concepts：蓝色
  - people：绿色
  - sources：琥珀色
  - deep dives：紫色
  - queries：红色
  - index：灰色

## 不是什么

- 不是 Web 应用
- 不是托管式 wiki 服务
- 不是全自动 RAG pipeline
- 不是把阅读、判断、综合全部硬编码成脚本的系统

`compile`、`query` 和 `deep-dive` 是有意保留给 Codex 的模型引导工作流。脚本负责确定性的文件、目录、抓取、检查；Codex 负责理解、综合、链接和解释。

## 运行要求

必需：

- 支持本地 skill 的 Codex
- Python 3.9+

推荐：

- Git：如果 wiki 本身在 Git 仓库中，脚本可以在变更后自动提交
- Node.js 和 `npm`：用于可选的 `qmd` 搜索和 Marp 幻灯片支持
- 至少一个 PDF reader 包，用于论文精读：
  - `pymupdf4llm`
  - `pymupdf`
  - `pypdf`

开发校验额外需要：

- `PyYAML`

## 安装

### 1. 克隆仓库

```bash
git clone https://github.com/PangJiangShuan/llm-wiki-codex.git
cd llm-wiki-codex
```

### 2. 安装 Codex skill

推荐用软链接：

```bash
mkdir -p ~/.codex/skills
ln -s "$(pwd)/llm-wiki" ~/.codex/skills/llm-wiki
```

也可以复制目录：

```bash
mkdir -p ~/.codex/skills
cp -R llm-wiki ~/.codex/skills/llm-wiki
```

然后重启 Codex，或者新开一个 Codex 会话，让 skill 稳定被发现。

### 3. 安装可选运行时依赖

```bash
bash llm-wiki/scripts/bootstrap_deps.sh
```

这个脚本会把 `@tobilu/qmd` 和 `@marp-team/marp-cli` 安装到 `llm-wiki/.runtime/`。如果机器上没有 `npm`，核心 skill 仍然可用，只是没有这两个增强功能。

### 4. 检查环境

```bash
python3 llm-wiki/scripts/wiki_admin.py doctor
```

脚本化场景可以使用 JSON 输出：

```bash
python3 llm-wiki/scripts/wiki_admin.py doctor --json
```

## Codex 快速开始

示例提示词：

```text
用 $llm-wiki 构建一个 JEPA 相关的知识库。
用 $llm-wiki 初始化一个名为 ai-research 的 wiki，主题是“AI 论文和系统”。
用 $llm-wiki 收录 https://arxiv.org/abs/2301.08243。
用 $llm-wiki 把 raw 里的未整理资料编译成长期 wiki 页面。
用 $llm-wiki 基于这个 wiki 回答：I-JEPA 和 V-JEPA 有什么区别？并归档答案。
用 $llm-wiki 精读这篇论文，写成中文专家报告。
用 $llm-wiki 检查当前 wiki。
```

英文提示也可以：

```text
Use $llm-wiki to initialize a wiki named ai-research with focus "AI papers and systems".
Use $llm-wiki to read this paper like an expert and save a deep dive.
Use $llm-wiki to lint the active wiki.
```

## 终端命令

管理脚本：

```bash
python3 llm-wiki/scripts/wiki_admin.py list
python3 llm-wiki/scripts/wiki_admin.py detect
python3 llm-wiki/scripts/wiki_admin.py doctor
python3 llm-wiki/scripts/wiki_admin.py bootstrap-deps
python3 llm-wiki/scripts/wiki_admin.py init my-topic --focus "my research domain"
python3 llm-wiki/scripts/wiki_admin.py ingest /absolute/path/to/source.md
python3 llm-wiki/scripts/wiki_admin.py ingest https://arxiv.org/abs/2301.08243
python3 llm-wiki/scripts/wiki_admin.py mark-compiled raw/articles/example.md page-one page-two
python3 llm-wiki/scripts/wiki_admin.py lint
python3 llm-wiki/scripts/wiki_admin.py remove my-topic --yes
```

论文读取脚本：

```bash
python3 llm-wiki/scripts/read_paper.py /absolute/path/to/paper.pdf
python3 llm-wiki/scripts/read_paper.py raw/articles/paper-manifest.md --pages 1-5 --format markdown
python3 llm-wiki/scripts/read_paper.py raw/articles/paper-manifest.md --format json --include-markdown
```

底层 lint 引擎：

```bash
python3 llm-wiki/scripts/lint_wiki.py /path/to/wiki-root
python3 llm-wiki/scripts/lint_wiki.py /path/to/wiki-root --json
```

## 默认 Wiki 根目录

没有显式传入 wiki 路径时，脚本按下面顺序解析根目录：

1. `LLM_WIKI_ROOT`
2. `~/workspace/LLM-Wikis`

新建 wiki 默认位于：

```text
~/workspace/LLM-Wikis/<wiki-name>/
```

如果你想放到别的位置，例如 Obsidian vault：

```bash
export LLM_WIKI_ROOT="$HOME/ObsidianVault/03-Resources"
```

active wiki 的检测方式是从当前工作目录向上查找，直到遇到同时包含下面内容的目录：

- `wiki/`
- `CODEX.md` 或 `CLAUDE.md`

如果当前目录找不到 active wiki，但默认根目录下只有一个 wiki，脚本也可以自动使用那个 wiki。

## 新建 Wiki 的目录结构

```text
<wiki-root>/
├── raw/
│   ├── articles/
│   └── attachments/
├── wiki/
│   ├── concepts/
│   ├── people/
│   ├── sources/
│   ├── deep-dives/
│   ├── queries/
│   └── index.md
├── outputs/
│   └── reports/
├── .obsidian/
│   └── graph.json
├── CODEX.md
├── log.md
├── .gitignore
└── qmd.yml
```

## 页面类型

wiki 使用 frontmatter 标记页面类型：

- `concept`：长期知识图谱节点，位于 `wiki/concepts/`
- `person`：人物和贡献者，位于 `wiki/people/`
- `source-summary`：简洁来源摘要，位于 `wiki/sources/`
- `deep-dive`：专家精读报告，位于 `wiki/deep-dives/`
- `query-output`：归档问答，位于 `wiki/queries/`

概念页应包含 `Counter-Arguments and Gaps` 章节。中英文 deep dive 文件名应使用 `.zh.md` 或 `.en.md` 后缀。

## 仓库结构

```text
llm-wiki-codex/
├── README.md
├── README.zh-CN.md
├── LICENSE
├── CHANGELOG.md
├── CONTRIBUTING.md
├── RELEASING.md
├── scripts/
│   └── repo_check.sh
└── llm-wiki/
    ├── SKILL.md
    ├── agents/
    │   └── openai.yaml
    ├── references/
    │   ├── operation-guide.md
    │   ├── frontmatter-schemas.md
    │   ├── paper-reading-protocol.md
    │   └── deep-dive-style.md
    └── scripts/
        ├── bootstrap_deps.sh
        ├── lint_wiki.py
        ├── read_paper.py
        └── wiki_admin.py
```

## 开发与校验

安装校验依赖：

```bash
python3 -m pip install PyYAML
```

运行仓库检查：

```bash
bash scripts/repo_check.sh
```

检查脚本会：

- 编译 Python helper scripts
- 校验 skill metadata
- 执行可选依赖 bootstrap
- 运行 `doctor`
- 做一轮 `init`、`ingest`、`lint`、`remove` 的端到端 smoke test

GitHub Actions 会通过 `.github/workflows/validate.yml` 跑同样的检查。

## 开源说明

- `llm-wiki/.runtime/` 是本地生成目录，不应提交
- `.DS_Store` 和 Python 缓存已忽略
- 本仓库包含的是 Codex skill 适配版，不包含原始 Claude 插件打包结构
- 这个工具是 local-first 的，不依赖数据库或托管服务

## 致谢

本项目的思路来自并改造自：

- [ekadetov/llm-wiki](https://github.com/ekadetov/llm-wiki)

## 许可证

MIT，见 [LICENSE](./LICENSE)。
