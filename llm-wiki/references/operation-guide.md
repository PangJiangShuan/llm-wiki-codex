# LLM Wiki Operation Guide

This Codex version keeps the original llm-wiki mental model but removes Claude-only plugin mechanics.

## Root Resolution

Use this order when picking the wiki base root:

1. explicit user-provided path
2. `LLM_WIKI_ROOT`
3. `~/workspace/LLM-Wikis`

This repository uses `~/workspace/LLM-Wikis` as the default home for newly created wikis.
If a user wants another root, such as an Obsidian vault, they should set `LLM_WIKI_ROOT` explicitly.

Within an existing wiki, active wiki detection should accept either `CODEX.md` or `CLAUDE.md` plus a `wiki/` directory.

## Canonical Layout

```text
<wiki-root>/
|- raw/
|  |- articles/
|  `- attachments/
|- wiki/
|  |- concepts/
|  |- people/
|  |- sources/
|  |- queries/
|  `- index.md
|- outputs/
|  `- reports/
|- CODEX.md
|- log.md
|- .gitignore
`- qmd.yml
```

## Compile Standards

Compile is the key compounding step.

For each selected raw source:

1. Read the clean source manifest in `raw/articles/`.
2. If the source is a paper or binary attachment, open the original file from `raw/attachments/`.
3. Create or update one source-summary page in `wiki/sources/`.
3. Extract entities worth long-term retention:
   - concepts
   - people
   - organizations
   - events
4. Update existing pages in `wiki/concepts/` and `wiki/people/` rather than overwriting them blindly.
5. Add `[[wikilinks]]` on first natural mention for related pages.
6. Mark the raw manifest as compiled and record the page stems it produced.
7. Run a backlink audit using `rg` or `rg -l`.
8. Update `wiki/index.md`.
9. Append a log entry.

Target article sizes:

- concept pages: 800 to 2000 words
- source summaries: 300 to 600 words

If a page grows past 2000 words, consider splitting it into focused subtopics with links between them.

## Query Standards

When answering a question from the wiki:

1. Find candidate pages through `qmd` if available, otherwise by reading `wiki/index.md` and using `rg`.
2. Read the most relevant pages, then follow one hop of relevant `[[wikilinks]]`.
3. Distinguish sourced facts from your inference.
4. Cite with `[[wikilinks]]`.
5. File the answer to `wiki/queries/`.

Use format cues from the user:

- default: prose with inline citations
- "table": markdown table
- "slides": Marp markdown if Marp is available

## Lint Standards

Lint should look for:

- dead links
- orphan pages
- stale pages
- missing sections
- contradictions already marked with warning callouts
- index drift
- uncompiled raw source manifests
- raw manifests that point to missing PDFs or missing compiled targets

Use the deterministic lint script first, then do one human pass for higher-level gaps and growth opportunities.

## Git Behavior

If the wiki sits inside a git repository:

- stage only the relevant wiki path
- commit with an operation-specific message when changes are real

If no git repository is present, do not fail the workflow. Report that changes were saved without a commit.

## qmd And Marp

`qmd` and `marp-cli` are optional.

- Install them with `bash scripts/bootstrap_deps.sh` or `python3 scripts/wiki_admin.py bootstrap-deps`
- This requires a machine-level `npm`. Some Codex app bundles ship `node` without `npm`, so bootstrap may report that clearly instead of installing.
- Prefer them when the wiki is large or the user explicitly wants hybrid search or slide rendering
- Fall back gracefully when they are absent

## Troubleshooting

When installation or discovery looks wrong, run:

```bash
python3 scripts/wiki_admin.py doctor
```

This reports:

- base root resolution
- active wiki detection
- Python, Git, Node, and npm availability
- local `qmd` and Marp installation status
