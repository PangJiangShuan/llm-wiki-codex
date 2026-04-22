---
name: llm-wiki
description: Use when the user wants to turn raw material into a durable markdown or Obsidian wiki, maintain or query an existing wiki, or ask for a paper/article to be explained as a rigorous expert deep dive. All newly written wiki content should follow the user's language preference by default. Deep dives should live in a dedicated deep-dives folder and can optionally produce paired Chinese and English markdown files with mutual links. This also applies to Chinese requests such as 知识库, 维基, 资料整理, 文献整理, 深度解读, and 详细解读.
---

# LLM Wiki

## Mission

Turn scattered source material into a durable, navigable markdown wiki.

This skill has two lanes:

- `wiki lane`: init, ingest, compile, query, lint, and maintain a long-lived knowledge base
- `deep-dive lane`: when the user wants a detailed article or paper explanation, write it like a senior expert's close reading: section-aware, technically rigorous, implementation-conscious, formula-aware, and saved under a dedicated `deep-dives/` folder rather than mixed into `sources/`

Typical Chinese triggers include `知识库`, `维基`, `资料整理`, `文献整理`, `沉淀成 wiki`, `深度解读`, `详细解读`, `像博客一样讲明白这篇文章`.

## First Move

1. Resolve the active wiki in this order:
   - explicit path from the user
   - walk up from the current directory until a folder contains `wiki/` plus `CODEX.md` or `CLAUDE.md`
   - look under the default wiki base root
2. If the task is only a one-off article deep dive and no wiki exists, work directly from the source. Create wiki artifacts only if the user asks or a wiki is already active.
3. If discovery or environment looks wrong, run `python3 scripts/wiki_admin.py doctor`.

Default wiki base root resolution:

- `LLM_WIKI_ROOT`
- `~/workspace/LLM-Wikis`

When the user asks to initialize a wiki without giving a path, create it under that base root by default.

If a user wants a different location, including an Obsidian vault, tell them to set `LLM_WIKI_ROOT=/their/preferred/path`.

Initialization path guardrails:

- Do not pass `--base-root` to `init` just because the current project or chat has a workspace directory.
- Before creating a new wiki, state the resolved target path in your progress update.
- Use `python3 scripts/wiki_admin.py init <name> ...` with no `--base-root` unless the user explicitly provided a different wiki base path.
- If the user explicitly wants a different base path, prefer asking them to set `LLM_WIKI_ROOT` and then run `init` normally.
- If an explicit one-off custom base root is unavoidable, use `--base-root <path> init <name> --allow-custom-root ...` only after confirming that exact target path with the user.

## Language Policy

All newly written wiki content should follow the user's preferred language, not just deep dives.

This applies to:

- concept pages
- person pages
- source summaries
- query outputs
- deep-dive reports
- index notes and short catalog descriptions

Default rules:

- if the user writes in Chinese and does not ask otherwise, write in Chinese
- if the user writes in English and does not ask otherwise, write in English
- keep technical terms or proper nouns in English when that improves precision
- do not force bilingual output unless the user explicitly asks for it

## Non-Negotiables

- Treat `raw/` as immutable source storage.
- Treat `wiki/` as Codex-owned synthesis.
- Preserve existing pages; extend them instead of overwriting them blindly.
- Use lowercase kebab-case filenames and `[[wikilinks]]` for internal references.
- Separate source-backed facts from your inference when the distinction matters.
- Write new pages in the user's preferred language unless a page is intentionally language-specific.
- Keep `wiki/concepts/` and `wiki/people/` as the true knowledge graph backbone.
- Treat `wiki/sources/` as evidence summaries and `wiki/deep-dives/` as reading reports, not as core graph nodes.
- After material wiki changes, update `wiki/index.md` and append to `log.md`.

## Deterministic Commands

Prefer the helper script for filesystem operations:

- `python3 scripts/wiki_admin.py list`
- `python3 scripts/wiki_admin.py doctor`
- `python3 scripts/wiki_admin.py init <name> --focus "<domain focus>"`
- `python3 scripts/wiki_admin.py ingest <path-or-url>`
- `python3 scripts/wiki_admin.py mark-compiled <raw-manifest> <page-stem> [<page-stem> ...]`
- `python3 scripts/wiki_admin.py lint`
- `python3 scripts/wiki_admin.py bootstrap-deps`
- `python3 scripts/wiki_admin.py remove <name> --yes`

Use Codex itself, not a rigid script, for synthesis-heavy work such as compile, query, and deep explanation.

## Workflow

### 1. Init

Use `init` to scaffold a new wiki. Default layout is:

- `raw/articles/`
- `raw/attachments/`
- `wiki/concepts/`
- `wiki/people/`
- `wiki/sources/`
- `wiki/deep-dives/`
- `wiki/queries/`
- `outputs/reports/`
- `CODEX.md`
- `wiki/index.md`
- `log.md`

### 2. Ingest

Use `ingest` for deterministic source acquisition.

- text-like files become clean manifests under `raw/articles/`
- PDFs and other binaries go to `raw/attachments/`
- URLs are fetched and normalized into manifests
- arXiv and direct PDF links keep the original file and create a manifest

After ingest, tell the user what was saved and whether the next step should be `compile`, `query`, or `deep-dive`.

### 3. Compile Into The Wiki

Use compile when raw material should become durable knowledge.

Minimum compile flow:

1. Read `CODEX.md` or `CLAUDE.md`, then `wiki/index.md`.
2. Identify the raw sources worth compiling now.
3. Create or update:
   - one source page in `wiki/sources/`
   - related durable pages in `wiki/concepts/`, `wiki/people/`, or other relevant sections
4. Add natural cross-links with `[[wikilinks]]`.
5. Update `wiki/index.md` and `log.md`.
6. Run `mark-compiled` for the raw manifest.

When writing or updating durable pages during compile, use the user's preferred language by default.

Read [references/operation-guide.md](references/operation-guide.md) before larger compile or migration work.

Graph discipline:

- Concepts, people, methods, datasets, tasks, and systems belong in the durable knowledge graph.
- Source summaries, queries, and deep dives are support artifacts and should not be used as the main graph backbone.
- If asked to draw a knowledge graph, only include real knowledge entities unless the user explicitly asks for source or note nodes.

### 4. Query The Wiki

Use query when the user wants answers grounded in the existing wiki.

1. Search with `qmd` if available; otherwise use `wiki/index.md`, `rg`, and targeted page reads.
2. Read the best candidate pages and follow one hop of relevant links.
3. Answer clearly and cite with `[[wikilinks]]` when saving into the wiki.
4. Save durable answers to `wiki/queries/<slug>.md`.

Write query outputs in the user's preferred language unless they explicitly ask for another language.

### 5. Deep Dive An Article Or Paper

Use deep-dive mode when the user wants more than a summary.

Good triggers:

- `详细解读这篇文章`
- `像资深专家写博客一样讲明白`
- `不要只总结，讲清楚它到底在说什么`
- `Explain this paper like an expert, but make it easy to follow`

Deep-dive rules:

1. Read the original source first. If a wiki exists, also read the relevant source page and nearby concept pages.
2. Do a paper-grade close reading, not a summary pass. That means reading the paper section by section, checking figures, experiments, appendix details, and implementation notes.
3. Use the user's language preference by default.
4. If the user writes in Chinese and does not ask otherwise, write the report in Chinese. Technical terms may stay in English where that improves precision.
5. Only produce paired Chinese and English outputs when the user explicitly asks for both languages.
6. Do not place Chinese and English deep dives in the same markdown file.
7. Save deep dives under `wiki/deep-dives/`, not under `wiki/sources/`.
8. For bilingual output, save sibling files with mutual links.
9. Explain the article's story arc, problem setup, method, formulas, implementation details, experiments, evidence chain, assumptions, and limits.
10. Use markdown math consistently: `$...$` for inline math and `$$...$$` for display math.
11. Prefer direct PDF parsing with a high-quality reader. Install a better reader when needed instead of relying only on abstract-level metadata.
12. Use `python3 scripts/read_paper.py <pdf-or-manifest>` when you need section outlines, markdown extraction, or equation candidates from a paper PDF.

Follow [references/paper-reading-protocol.md](references/paper-reading-protocol.md) for the reading workflow and [references/deep-dive-style.md](references/deep-dive-style.md) for writing style.

### 6. Lint And Maintenance

Use `lint` first for deterministic checks, then do one human pass for higher-level issues.

Review:

- dead links
- orphan pages
- stale pages
- index drift
- uncompiled raw sources
- missing attachments or compile targets
- obvious structural gaps in important pages

## References

- [references/operation-guide.md](references/operation-guide.md): canonical wiki operations
- [references/frontmatter-schemas.md](references/frontmatter-schemas.md): page schemas
- [references/paper-reading-protocol.md](references/paper-reading-protocol.md): section-by-section expert reading protocol
- [references/deep-dive-style.md](references/deep-dive-style.md): senior-expert report style and language policy

## Scripts

- `scripts/wiki_admin.py`: deterministic admin commands
- `scripts/lint_wiki.py`: low-level lint engine
- `scripts/read_paper.py`: structured paper reader for PDFs or raw manifests
- `scripts/bootstrap_deps.sh`: optional `qmd` and `marp-cli` bootstrapper
