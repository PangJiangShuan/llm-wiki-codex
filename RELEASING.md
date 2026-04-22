# Releasing

Use this checklist before publishing or tagging a new release.

## Release Checklist

- Confirm the repository name and clone URLs in:
  - `README.md`
  - `README.zh-CN.md`
- Review `CHANGELOG.md` and move relevant items out of `Unreleased` if you are cutting a tagged release
- Run the full repository checks:

```bash
bash scripts/repo_check.sh
```

- Confirm root docs are up to date:
  - `README.md`
  - `README.zh-CN.md`
  - `CONTRIBUTING.md`
  - `CHANGELOG.md`
- Confirm skill docs are still aligned:
  - `llm-wiki/SKILL.md`
  - `llm-wiki/agents/openai.yaml`
  - `llm-wiki/references/operation-guide.md`
  - `llm-wiki/references/frontmatter-schemas.md`
- Confirm generated local artifacts are not being committed:
  - `llm-wiki/.runtime/`
  - `.DS_Store`
  - `__pycache__/`
- Review GitHub templates and workflow if contribution flow changed:
  - `.github/ISSUE_TEMPLATE/`
  - `.github/pull_request_template.md`
  - `.github/workflows/validate.yml`
- Verify the MIT license file is present
- If you are publishing a GitHub release, create a short release summary based on `CHANGELOG.md`

## Recommended Tag Flow

Example:

```bash
git tag -a v0.1.0 -m "v0.1.0"
git push origin v0.1.0
```

Then create the GitHub release notes from the changelog entry for that version.
