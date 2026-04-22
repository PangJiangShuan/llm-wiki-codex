#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TMP_DIR"' EXIT

cd "$ROOT_DIR"

echo "[repo-check] Python syntax"
python3 -m py_compile \
  llm-wiki/scripts/wiki_admin.py \
  llm-wiki/scripts/lint_wiki.py \
  llm-wiki/scripts/read_paper.py

echo "[repo-check] Metadata validation"
python3 - <<'PY'
import pathlib
import re
import sys

import yaml

root = pathlib.Path.cwd()
skill = root / "llm-wiki" / "SKILL.md"
openai_yaml = root / "llm-wiki" / "agents" / "openai.yaml"

text = skill.read_text(encoding="utf-8")
match = re.match(r"^---\n(.*?)\n---\n", text, re.DOTALL)
if not match:
    raise SystemExit("SKILL.md is missing YAML frontmatter")

frontmatter = yaml.safe_load(match.group(1))
for key in ("name", "description"):
    if not frontmatter.get(key):
        raise SystemExit(f"SKILL.md frontmatter is missing '{key}'")

data = yaml.safe_load(openai_yaml.read_text(encoding="utf-8"))
interface = data.get("interface", {})
for key in ("display_name", "short_description", "default_prompt"):
    if not interface.get(key):
        raise SystemExit(f"agents/openai.yaml is missing interface.{key}")

print("metadata ok")
PY

echo "[repo-check] Optional dependency bootstrap"
bash llm-wiki/scripts/bootstrap_deps.sh
python3 llm-wiki/scripts/wiki_admin.py doctor --json >/dev/null

export LLM_WIKI_ROOT="$TMP_DIR/wikis"
mkdir -p "$LLM_WIKI_ROOT"

SOURCE_FILE="$TMP_DIR/source.md"
cat > "$SOURCE_FILE" <<'EOF'
# Demo Source

Markdown is a lightweight markup language created by John Gruber.
It is commonly used in knowledge bases, documentation, and note-taking tools.
EOF

echo "[repo-check] End-to-end smoke test"
python3 llm-wiki/scripts/wiki_admin.py init demo-wiki
python3 llm-wiki/scripts/wiki_admin.py ingest "$SOURCE_FILE" --wiki-root "$LLM_WIKI_ROOT/demo-wiki"
cat > "$LLM_WIKI_ROOT/demo-wiki/wiki/concepts/demo-source.md" <<'EOF'
---
date: 2026-01-01
tags: [demo]
type: concept
status: active
language: en
---
# Demo Source

Demo page created by the repository smoke test.

## Details

Markdown is useful for documentation and local knowledge bases.

## See Also
- [[index]]

## Counter-Arguments and Gaps

This is a minimal fixture, not a real compiled knowledge page.
EOF
python3 - <<'PY'
import pathlib
import os

index = pathlib.Path(os.environ["LLM_WIKI_ROOT"]) / "demo-wiki" / "wiki" / "index.md"
text = index.read_text(encoding="utf-8")
text = text.replace(
    "## Core Concepts\n<!--",
    "## Core Concepts\n- [[demo-source]] -- smoke-test concept page (2026-01-01)\n<!--",
)
index.write_text(text, encoding="utf-8")
PY
python3 llm-wiki/scripts/wiki_admin.py mark-compiled demo-source demo-source --wiki-root "$LLM_WIKI_ROOT/demo-wiki"
python3 llm-wiki/scripts/wiki_admin.py lint --wiki-root "$LLM_WIKI_ROOT/demo-wiki"
python3 llm-wiki/scripts/wiki_admin.py remove demo-wiki --yes

echo "[repo-check] OK"
