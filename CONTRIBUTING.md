# Contributing

Thanks for helping improve LLM Wiki for Codex.

This repository is small on purpose: the skill instructions stay inside `llm-wiki/`, while repository-level collaboration docs live at the root.

## Ways To Contribute

- report bugs
- propose new workflows
- improve Codex prompt ergonomics
- improve wiki scaffolding, linting, and validation scripts
- improve docs in English or Simplified Chinese

## Development Principles

- Keep the skill focused on the LLM wiki workflow
- Prefer simple, local-file-based behavior over external services
- Keep `SKILL.md` concise and move deeper details into `references/`
- Treat `compile` and `query` as model-guided workflows, not rigid automation
- Avoid committing generated local runtime files such as `llm-wiki/.runtime/`

## Local Setup

1. Clone the repository.
2. Ensure Python 3.9+ is available.
3. Ensure Node.js with `npm` is available if you want to validate optional `qmd` and Marp support.
4. Run the repository checks:

```bash
bash scripts/repo_check.sh
```

## Pull Request Expectations

- Keep changes scoped and easy to review
- Update documentation when behavior changes
- Update both `README.md` and `README.zh-CN.md` when installation or usage changes
- Add an entry to `CHANGELOG.md` under `Unreleased` for user-visible changes
- If you change skill metadata, keep `llm-wiki/SKILL.md` and `llm-wiki/agents/openai.yaml` aligned

## Documentation Conventions

- Root-level docs are repository-facing and can be bilingual
- Skill-facing operational guidance belongs in:
  - `llm-wiki/SKILL.md`
  - `llm-wiki/references/operation-guide.md`
  - `llm-wiki/references/frontmatter-schemas.md`
- Do not add extra docs inside the skill folder unless they directly help Codex perform the task

## Validation Checklist

Before opening a PR, run:

```bash
bash scripts/repo_check.sh
```

This covers:

- Python syntax checks
- skill metadata checks
- optional dependency bootstrap
- an end-to-end smoke test for `init`, `ingest`, `lint`, and `remove`

## Commit Style

Any clear commit style is fine, but concise action-oriented messages are preferred, for example:

- `docs: improve install guide`
- `ci: add repo validation workflow`
- `skill: tighten wiki query guidance`
- `scripts: fix lint edge case`
