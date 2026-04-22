# LLM Wiki for Codex

[简体中文说明](./README.zh-CN.md)

LLM Wiki for Codex is a local Codex skill for turning scattered source material into a durable Markdown or Obsidian-friendly knowledge base.

It adapts the original [ekadetov/llm-wiki](https://github.com/ekadetov/llm-wiki) idea from the Claude Code plugin world into a Codex skill plus deterministic helper scripts. The core design is simple:

- immutable source material goes in `raw/`
- Codex-authored synthesis goes in `wiki/`
- concept and people pages form the durable knowledge graph
- source summaries, query answers, and deep dives support that graph
- lint reports keep the wiki maintainable over time

This repository is intended to be usable as-is for local work and straightforward to publish as an open-source project.

## What It Does

### Wiki Lane

- Initialize a new wiki workspace with a consistent layout
- Ingest local Markdown/text/CSV/JSON/HTML files, PDFs, URLs, arXiv URLs, and direct PDF URLs
- Store immutable originals under `raw/articles/` and `raw/attachments/`
- Guide Codex to compile raw material into linked concept, person, and source-summary pages
- Answer questions from the existing wiki and file durable answers under `wiki/queries/`
- Mark raw manifests as compiled and record which wiki pages were produced
- Lint dead links, duplicate slugs, orphan pages, stale pages, index drift, misplaced page types, missing source metadata, uncompiled raw sources, and deep-dive filename conventions

### Deep-Dive Lane

- Read papers and articles as expert close readings rather than abstract-level summaries
- Save detailed reports under `wiki/deep-dives/`
- Use `read_paper.py` to extract outlines, Markdown text, page ranges, and equation candidates from PDFs or raw manifests
- Explain story arc, method, formulas, implementation details, experiments, evidence chain, misreadings, limitations, and final judgment
- Follow the user's working language by default; bilingual output is supported only when explicitly requested

### Obsidian-Friendly Output

- Uses Obsidian-style `[[wikilinks]]`
- Creates `.obsidian/graph.json` for new wikis
- Defaults the graph view to the core knowledge graph by hiding query, source-summary, and deep-dive support pages
- Adds graph color groups by page type:
  - concepts: blue
  - people: green
  - sources: amber
  - deep dives: purple
  - queries: red
  - index: gray

## What It Is Not

- Not a web app
- Not a hosted wiki server
- Not a fully automated RAG pipeline
- Not a replacement for human or model judgment during synthesis

`compile`, `query`, and `deep-dive` are intentionally Codex-guided workflows. The scripts handle deterministic filesystem operations; Codex handles reading, synthesis, linking, and explanation.

## Requirements

Required:

- Codex with local skill support
- Python 3.9+

Recommended:

- Git, if you want wiki changes committed automatically when the wiki itself is inside a Git repository
- Node.js with `npm`, if you want optional `qmd` search and Marp slide support
- At least one PDF reader package for paper deep dives:
  - `pymupdf4llm`
  - `pymupdf`
  - `pypdf`

Development validation additionally needs:

- `PyYAML`

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/<your-account>/llm-wiki-codex.git
cd llm-wiki-codex
```

### 2. Install the Codex skill

Symlink the skill folder:

```bash
mkdir -p ~/.codex/skills
ln -s "$(pwd)/llm-wiki" ~/.codex/skills/llm-wiki
```

Or copy it:

```bash
mkdir -p ~/.codex/skills
cp -R llm-wiki ~/.codex/skills/llm-wiki
```

Restart Codex or open a new Codex session so the skill is discovered reliably.

### 3. Install optional runtime dependencies

```bash
bash llm-wiki/scripts/bootstrap_deps.sh
```

This installs `@tobilu/qmd` and `@marp-team/marp-cli` into `llm-wiki/.runtime/`. If `npm` is unavailable, the core skill still works.

### 4. Check the environment

```bash
python3 llm-wiki/scripts/wiki_admin.py doctor
```

Use JSON output when scripting:

```bash
python3 llm-wiki/scripts/wiki_admin.py doctor --json
```

## Quick Start In Codex

Example prompts:

```text
Use $llm-wiki to initialize a wiki named ai-research with focus "AI papers and systems".
Use $llm-wiki to ingest https://arxiv.org/abs/2301.08243.
Use $llm-wiki to compile unprocessed raw sources into durable wiki pages.
Use $llm-wiki to answer "How does I-JEPA differ from V-JEPA?" from the wiki and file the answer.
Use $llm-wiki to read this paper like an expert and save a Chinese deep dive.
Use $llm-wiki to lint the active wiki.
```

Chinese examples:

```text
用 $llm-wiki 构建一个 JEPA 相关的知识库。
用 $llm-wiki 精读这篇论文，写成中文专家报告。
用 $llm-wiki 基于现有 wiki 回答：V-JEPA 2 的证据链是什么？
```

## Terminal Commands

Administrative helper:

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

Paper reader helper:

```bash
python3 llm-wiki/scripts/read_paper.py /absolute/path/to/paper.pdf
python3 llm-wiki/scripts/read_paper.py raw/articles/paper-manifest.md --pages 1-5 --format markdown
python3 llm-wiki/scripts/read_paper.py raw/articles/paper-manifest.md --format json --include-markdown
```

Low-level lint engine:

```bash
python3 llm-wiki/scripts/lint_wiki.py /path/to/wiki-root
python3 llm-wiki/scripts/lint_wiki.py /path/to/wiki-root --json
```

## Default Wiki Root

When no explicit wiki path is provided, the helper resolves the base root in this order:

1. `LLM_WIKI_ROOT`
2. `~/workspace/LLM-Wikis`

New wikis are created under:

```text
~/workspace/LLM-Wikis/<wiki-name>/
```

To use another durable location, such as an Obsidian vault:

```bash
export LLM_WIKI_ROOT="$HOME/ObsidianVault/03-Resources"
```

The active wiki is detected by walking upward from the current working directory until a folder contains:

- `wiki/`
- `CODEX.md` or `CLAUDE.md`

If exactly one wiki exists under the base root, the helper can also use that wiki when no active wiki is detected from `cwd`.

## Created Wiki Layout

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

## Page Types

The wiki uses frontmatter-backed page types:

- `concept`: durable knowledge graph nodes under `wiki/concepts/`
- `person`: people and contributors under `wiki/people/`
- `source-summary`: concise evidence summaries under `wiki/sources/`
- `deep-dive`: expert reading reports under `wiki/deep-dives/`
- `query-output`: filed answers under `wiki/queries/`

Concept pages are expected to include a `Counter-Arguments and Gaps` section. Deep dives in Chinese or English use `.zh.md` or `.en.md` filename suffixes.

## Repository Layout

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

## Development And Validation

Install validation dependency:

```bash
python3 -m pip install PyYAML
```

Run repository checks:

```bash
bash scripts/repo_check.sh
```

The check script:

- compiles Python helper scripts
- validates skill metadata
- runs optional dependency bootstrap
- runs `doctor`
- performs an end-to-end smoke test for `init`, `ingest`, `lint`, and `remove`

GitHub Actions runs the same check through `.github/workflows/validate.yml`.

## Open Source Notes

- `llm-wiki/.runtime/` is generated locally and should not be committed
- `.DS_Store` and Python cache files are ignored
- The repository contains the Codex skill adaptation, not the original Claude plugin package
- The skill is intentionally local-first: no database or hosted service is required

## Attribution

Inspired by and adapted from:

- [ekadetov/llm-wiki](https://github.com/ekadetov/llm-wiki)

## License

MIT. See [LICENSE](./LICENSE).
