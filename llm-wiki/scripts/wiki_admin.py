#!/usr/bin/env python3
"""Administrative helper for the Codex version of llm-wiki."""

from __future__ import annotations

import argparse
import datetime as dt
import importlib.util
import json
import mimetypes
import os
import pathlib
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from typing import Iterable, Optional

SCHEMA_FILENAMES = ("CODEX.md", "CLAUDE.md")
SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
SKILL_DIR = SCRIPT_DIR.parent


CODEX_TEMPLATE = """# {name} Wiki Schema

## Domain Focus
- primary scope: {focus}
- preferred tags: {tags}
- keep the wiki tidy by separating concept pages, person pages, source summaries, deep reading reports, and query answers into their dedicated folders
- all newly written pages should follow the user's language preference by default
- keep deep reading reports under `wiki/deep-dives/` rather than mixing them into `wiki/sources/`
- for papers and reports, keep the immutable original file under `raw/attachments/` and a clean source manifest under `raw/articles/`
- every source-summary page should point back to its raw manifest through `source-file`
- after compile, mark the raw source as compiled and record which wiki pages were created from it
- keep the knowledge graph focused on real knowledge entities such as concepts, methods, systems, datasets, tasks, and people
- treat source summaries and deep dives as support artifacts, not graph backbone nodes

## Directory Layout
- raw/              -- immutable source drops. Do not rewrite them in place.
- raw/articles/     -- clean source manifests and extracted metadata.
- raw/attachments/  -- original PDFs and binary attachments.
- wiki/             -- Codex-owned pages.
- wiki/concepts/    -- durable concept and topic pages.
- wiki/people/      -- person pages.
- wiki/sources/     -- source-summary pages derived from raw sources.
- wiki/deep-dives/  -- detailed expert reading reports for individual papers or articles.
- wiki/index.md     -- catalog. Read this first before deeper navigation.
- wiki/queries/     -- filed query answers that may later be promoted.
- outputs/reports/  -- dated lint reports and related artifacts.
- log.md            -- append-only operation log.

## Entity Types And Templates

### language-rule
- if the user works in Chinese, write new pages in Chinese unless asked otherwise
- if the user works in English, write new pages in English unless asked otherwise
- technical terms may stay in English when they are clearer that way
- do not force bilingual output unless explicitly requested

### concept.md
---
date: YYYY-MM-DD
tags: [domain]
type: concept
status: active
language: zh  # optional
---
# Concept Name
One-paragraph summary.

## Details
...

## See Also
- <related-concept>

## Counter-Arguments and Gaps
...

### person.md
---
date: YYYY-MM-DD
tags: [domain, person]
type: person
status: active
language: zh  # optional
---
# Person Name
Role or affiliation.

## Key Contributions
...

## See Also
- <related-concept>

### source-summary.md
---
date: YYYY-MM-DD
tags: [domain]
type: source-summary
source-url: https://...
source-file: raw/articles/example-source.md
language: zh  # optional
---
# Source Title
One-paragraph summary.

## Key Points
...

## Entities Mentioned
- <person-or-concept>

### query-output.md
---
date: YYYY-MM-DD
tags: [domain]
type: query-output
question: "<original question>"
informed-by:
  - "<page-1>"
  - "<page-2>"
language: zh  # optional
status: filed
---
# Question Title
Synthesized answer with [[wikilink]] citations.

## Sources
- <page-1>
- <page-2>

### deep-dive.md
---
date: YYYY-MM-DD
tags: [domain]
type: deep-dive
question: "<what is this paper really showing?>"
based-on:
  - "raw/articles/example-source.md"
  - "[[example-source-page]]"
source-page: "[[example-source-page]]"
audience: informed-generalist
language: zh
paired-with: "[[example-paper.en]]"
status: filed
---
# Clear Reading Title
一句话判断。

## 论文从什么故事出发
...

## 这篇文章真正想解决的问题
...

## 论文的核心主张
...

## 按章节精读
...

## 核心公式怎么理解
Use `$...$` for inline math and `$$...$$` for display math.

## 实现细节与复现要点
...

## 这篇文章是怎么证明自己的
...

## 局限与保留意见
...

## 最终评价
...

## Naming Conventions
- all filenames use lowercase-kebab-case.md
- internal links use Obsidian-style wikilinks
- keep cross-links dense where content warrants it
- deep dives should live in `wiki/deep-dives/`
- do not merge Chinese and English deep dives into one file unless explicitly requested
- default to the user's preferred language rather than bilingual output

## Log Format
Append entries to log.md after every meaningful operation:
## [YYYY-MM-DD] <operation> | <title>
One-line summary.

## Index Format
wiki/index.md is a readable catalog. Format:
## Domain Name
- <page-name> -- one-line description (YYYY-MM-DD)

## Compile Rules
1. identify uncompiled raw sources
2. write or update one source-summary page per source
3. create or update linked concept and person pages
4. audit backlinks with rg before finishing
5. update wiki/index.md and log.md

## Deep-Dive Rules
1. deep dives are reading reports, not source summaries
2. save them to `wiki/deep-dives/`
3. read the original PDF, not just the abstract
4. explain important formulas, variables, and implementation choices
5. keep source summaries concise and keep deep analysis in deep-dive pages

## Query Rules
1. read wiki/index.md first
2. read the most relevant pages
3. answer with [[wikilink]] citations
4. file the answer to wiki/queries/
5. promote to wiki/ only when the user wants it
"""

INDEX_TEMPLATE = """# {name} Wiki Index

Last updated: {today}

## Core Concepts
<!--
- [[page-name]] -- description ({today})
-->

## People
<!--
- [[person-name]] -- role or relevance ({today})
-->

## Source Summaries
<!--
- [[source-summary]] -- what this source adds ({today})
-->

## Deep Dives
<!--
- [[paper-deep-dive]] -- expert reading report ({today})
-->
"""

LOG_TEMPLATE = """# {name} Wiki Log

<!-- Append only. Never edit existing entries.
## [{today}] ingest | Title
One-line description.
-->
"""

GITIGNORE_TEMPLATE = """.DS_Store
*.sqlite
*.sqlite-wal
*.sqlite-shm
.runtime/
"""

QMD_TEMPLATE = """collections:
  {name}:
    path: ./wiki
    pattern: "**/*.md"
"""
GRAPH_TEMPLATE = """{
  "collapse-filter": true,
  "search": "path:\\\"wiki/\\\" -path:\\\"wiki/queries/\\\" -path:\\\"wiki/sources/\\\" -path:\\\"wiki/deep-dives/\\\"",
  "showTags": false,
  "showAttachments": false,
  "hideUnresolved": true,
  "showOrphans": true,
  "collapse-color-groups": true,
  "colorGroups": [
    {
      "query": "path:\\\"wiki/concepts\\\"",
      "color": {
        "a": 1,
        "rgb": 3900150
      }
    },
    {
      "query": "path:\\\"wiki/people\\\"",
      "color": {
        "a": 1,
        "rgb": 1096065
      }
    },
    {
      "query": "path:\\\"wiki/sources\\\"",
      "color": {
        "a": 1,
        "rgb": 16096779
      }
    },
    {
      "query": "path:\\\"wiki/deep-dives\\\"",
      "color": {
        "a": 1,
        "rgb": 9133302
      }
    },
    {
      "query": "path:\\\"wiki/queries\\\"",
      "color": {
        "a": 1,
        "rgb": 15680580
      }
    },
    {
      "query": "path:\\\"wiki/index\\\"",
      "color": {
        "a": 1,
        "rgb": 6583435
      }
    }
  ],
  "collapse-display": true,
  "showArrow": false,
  "textFadeMultiplier": 0,
  "nodeSizeMultiplier": 1,
  "lineSizeMultiplier": 1,
  "collapse-forces": true,
  "centerStrength": 0.518713248970312,
  "repelStrength": 10,
  "linkStrength": 1,
  "linkDistance": 250,
  "scale": 1,
  "close": true
}
"""
FRONTMATTER_TITLE_RE = re.compile(r"^title:\s*(.+?)\s*$", re.MULTILINE)
FRONTMATTER_BLOCK_RE = re.compile(r"\A---\n(.*?)\n---\n?", re.DOTALL)
ARXIV_URL_RE = re.compile(r"arxiv\.org/(?:abs|pdf)/([^/?#]+)")


class HTMLTextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []

    def handle_data(self, data: str) -> None:
        chunk = data.strip()
        if chunk:
            self.parts.append(chunk)

    def as_text(self) -> str:
        text = "\n".join(self.parts)
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text.strip()


def today() -> str:
    return dt.date.today().isoformat()


def slugify(value: str) -> str:
    lowered = value.strip().lower()
    lowered = re.sub(r"[^\w\s-]", "", lowered)
    lowered = re.sub(r"[\s_]+", "-", lowered)
    lowered = re.sub(r"-{2,}", "-", lowered)
    return lowered.strip("-") or "untitled"


def normalize_tag_list(values: Optional[Iterable[str]]) -> str:
    if not values:
        return "[domain]"
    return "[" + ", ".join(values) + "]"


def safe_stem(*parts: str) -> str:
    pieces: list[str] = []
    for part in parts:
        candidate = slugify(part) if part else ""
        if candidate and candidate not in pieces:
            pieces.append(candidate)
    return "-".join(pieces) or "untitled"


def title_from_filename(filename_stem: str) -> str:
    cleaned = re.sub(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}-", "", filename_stem).strip("-")
    if not cleaned:
        cleaned = filename_stem
    return cleaned.replace("-", " ")


def resolve_base_root(explicit: Optional[str] = None) -> pathlib.Path:
    if explicit:
        return pathlib.Path(explicit).expanduser().resolve()
    env = pathlib.Path(os.environ["LLM_WIKI_ROOT"]).expanduser() if "LLM_WIKI_ROOT" in os.environ else None
    if env:
        return env.resolve()
    return (pathlib.Path.home() / "workspace" / "LLM-Wikis").resolve()


def default_base_root() -> pathlib.Path:
    return resolve_base_root(None)


def validate_init_base_root(base_root: pathlib.Path, explicit: Optional[str], allow_custom_root: bool) -> None:
    if not explicit:
        return

    expected = default_base_root()
    if base_root == expected:
        return

    if allow_custom_root:
        return

    raise SystemExit(
        "Refusing to initialize a wiki outside the default base root.\n"
        f"default_base_root: {expected}\n"
        f"requested_base_root: {base_root}\n"
        "Set LLM_WIKI_ROOT for a durable custom default, or rerun init with "
        "--allow-custom-root only after the user explicitly requested this location."
    )


def find_schema_file(root: pathlib.Path) -> Optional[pathlib.Path]:
    for filename in SCHEMA_FILENAMES:
        candidate = root / filename
        if candidate.exists():
            return candidate
    return None


def is_wiki_root(root: pathlib.Path) -> bool:
    return (root / "wiki").is_dir() and find_schema_file(root) is not None


def list_wikis(base_root: pathlib.Path) -> list[pathlib.Path]:
    if not base_root.exists():
        return []
    return sorted(
        [
            child
            for child in base_root.iterdir()
            if child.is_dir() and is_wiki_root(child)
        ]
    )


def detect_active_wiki(start_path: pathlib.Path) -> Optional[pathlib.Path]:
    current = start_path.resolve()
    for candidate in (current, *current.parents):
        if is_wiki_root(candidate):
            return candidate
    return None


def resolve_active_wiki(base_root: pathlib.Path, explicit: Optional[str] = None) -> pathlib.Path:
    if explicit:
        candidate = pathlib.Path(explicit).expanduser().resolve()
        if not is_wiki_root(candidate):
            raise SystemExit(f"{candidate} is not a valid wiki root")
        return candidate
    detected = detect_active_wiki(pathlib.Path.cwd())
    if detected:
        return detected
    candidates = list_wikis(base_root)
    if len(candidates) == 1:
        return candidates[0]
    if not candidates:
        raise SystemExit(
            f"No active wiki found. Create one with: python3 {SCRIPT_DIR / 'wiki_admin.py'} init <name>"
        )
    joined = "\n".join(f"- {path}" for path in candidates)
    raise SystemExit(f"Multiple wikis available. Specify one explicitly:\n{joined}")


def unique_path(path: pathlib.Path) -> pathlib.Path:
    if not path.exists():
        return path
    for index in range(2, 1000):
        candidate = path.with_name(f"{path.stem}-{index}{path.suffix}")
        if not candidate.exists():
            return candidate
    raise RuntimeError(f"Could not find unique filename for {path}")


def write_text(path: pathlib.Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def append_log(wiki_root: pathlib.Path, operation: str, title: str, summary: str) -> None:
    log_path = wiki_root / "log.md"
    if not log_path.exists():
        write_text(log_path, LOG_TEMPLATE.format(name=wiki_root.name, today=today()))
    with log_path.open("a", encoding="utf-8") as handle:
        handle.write(f"\n## [{today()}] {operation} | {title}\n{summary}\n")


def run_git(args: list[str], cwd: pathlib.Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(args, cwd=str(cwd), text=True, capture_output=True, check=False)


def git_commit_if_possible(target_path: pathlib.Path, message: str, *, stage: bool = True) -> str:
    repo_probe = run_git(["git", "-C", str(target_path), "rev-parse", "--show-toplevel"], target_path)
    if repo_probe.returncode != 0:
        return "Saved without git commit (no repository detected)."

    repo_root = pathlib.Path(repo_probe.stdout.strip())
    if stage:
        relpath = pathlib.Path(os.path.relpath(target_path, repo_root))
        run_git(["git", "-C", str(repo_root), "add", str(relpath)], repo_root)

    diff_probe = run_git(["git", "-C", str(repo_root), "diff", "--cached", "--quiet"], repo_root)
    if diff_probe.returncode == 0:
        return "No git commit created (no staged changes)."

    commit = run_git(["git", "-C", str(repo_root), "commit", "-m", message], repo_root)
    if commit.returncode != 0:
        stderr = commit.stderr.strip() or commit.stdout.strip() or "unknown git error"
        return f"Changes saved, but git commit failed: {stderr}"
    return f"Committed to git: {message}"


def build_frontmatter(meta: dict[str, object]) -> str:
    lines = ["---"]
    for key, value in meta.items():
        if isinstance(value, bool):
            rendered = "true" if value else "false"
            lines.append(f"{key}: {rendered}")
        elif isinstance(value, list):
            lines.append(f"{key}: {json.dumps(value, ensure_ascii=False)}")
        else:
            text = str(value)
            if any(char in text for char in [":", "#", '"']) or text.strip() != text:
                text = json.dumps(text, ensure_ascii=False)
            lines.append(f"{key}: {text}")
    lines.extend(["---", ""])
    return "\n".join(lines)


def parse_frontmatter_value(raw: str) -> object:
    if raw == "":
        return ""
    if raw in {"true", "false"}:
        return raw == "true"
    if raw[0] in {'[', '{', '"'}:
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            pass
    return raw.strip().strip('"').strip("'")


def split_frontmatter(text: str) -> tuple[dict[str, object], str]:
    match = FRONTMATTER_BLOCK_RE.match(text)
    if not match:
        return {}, text
    frontmatter: dict[str, object] = {}
    for line in match.group(1).splitlines():
        if not line.strip() or ":" not in line:
            continue
        key, raw = line.split(":", 1)
        frontmatter[key.strip()] = parse_frontmatter_value(raw.strip())
    return frontmatter, text[match.end():]


def write_markdown(path: pathlib.Path, meta: dict[str, object], body: str) -> None:
    cleaned_body = body.rstrip() + "\n"
    write_text(path, build_frontmatter(meta) + cleaned_body)


def infer_title_from_text(text: str, fallback: str) -> str:
    if text.startswith("---"):
        parts = text.split("---", 2)
        if len(parts) >= 3:
            match = FRONTMATTER_TITLE_RE.search(parts[1])
            if match:
                return match.group(1).strip().strip('"').strip("'")
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("# "):
            return stripped[2:].strip()
    return fallback


def read_local_text(path: pathlib.Path) -> str:
    for encoding in ("utf-8", "utf-8-sig", "latin-1"):
        try:
            return path.read_text(encoding=encoding)
        except UnicodeDecodeError:
            continue
    raise UnicodeDecodeError("utf-8", b"", 0, 1, f"Could not decode {path}")


def download_bytes(url: str) -> tuple[bytes, str | None]:
    curl = shutil.which("curl")
    prefers_curl = url.lower().endswith(".pdf") or "arxiv.org/pdf/" in url.lower()
    if prefers_curl and curl:
        result = subprocess.run(
            [curl, "-fsSL", "--http1.1", "--connect-timeout", "15", "--max-time", "120", url],
            capture_output=True,
            check=False,
        )
        if result.returncode == 0:
            return result.stdout, None

    request = urllib.request.Request(url, headers={"User-Agent": "Codex llm-wiki"})
    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            return response.read(), response.headers.get_content_type()
    except (urllib.error.URLError, OSError):
        if not curl:
            raise
        result = subprocess.run(
            [curl, "-fsSL", "--http1.1", "--connect-timeout", "15", "--max-time", "120", url],
            capture_output=True,
            check=False,
        )
        if result.returncode != 0:
            raise SystemExit(result.stderr.decode("utf-8", errors="replace").strip() or f"Failed to download {url}")
        return result.stdout, None


def fetch_url(url: str) -> tuple[str, str]:
    request = urllib.request.Request(url, headers={"User-Agent": "Codex llm-wiki"})
    with urllib.request.urlopen(request, timeout=30) as response:
        raw = response.read()
        content_type = response.headers.get_content_type()
        charset = response.headers.get_content_charset() or "utf-8"
    text = raw.decode(charset, errors="replace")
    if content_type == "text/html" or "<html" in text.lower():
        title_match = re.search(r"<title>(.*?)</title>", text, re.IGNORECASE | re.DOTALL)
        title = re.sub(r"\s+", " ", title_match.group(1)).strip() if title_match else urllib.parse.urlparse(url).netloc
        parser = HTMLTextExtractor()
        parser.feed(text)
        return title, parser.as_text()
    return urllib.parse.urlparse(url).path.rsplit("/", 1)[-1] or url, text


def parse_arxiv_id(source: str) -> Optional[str]:
    match = ARXIV_URL_RE.search(source)
    if not match:
        return None
    identifier = match.group(1)
    if identifier.endswith(".pdf"):
        identifier = identifier[:-4]
    return identifier


def fetch_arxiv_metadata(arxiv_id: str) -> dict[str, object]:
    api_url = f"https://export.arxiv.org/api/query?id_list={urllib.parse.quote(arxiv_id)}"
    raw, _ = download_bytes(api_url)
    root = ET.fromstring(raw)
    namespace = {"atom": "http://www.w3.org/2005/Atom"}
    entry = root.find("atom:entry", namespace)
    if entry is None:
        raise SystemExit(f"Could not resolve arXiv metadata for {arxiv_id}")

    title = " ".join((entry.findtext("atom:title", default="", namespaces=namespace) or "").split())
    summary = " ".join((entry.findtext("atom:summary", default="", namespaces=namespace) or "").split())
    authors = [
        " ".join((author.findtext("atom:name", default="", namespaces=namespace) or "").split())
        for author in entry.findall("atom:author", namespace)
        if (author.findtext("atom:name", default="", namespaces=namespace) or "").strip()
    ]
    canonical_id = arxiv_id
    id_text = entry.findtext("atom:id", default="", namespaces=namespace)
    if id_text:
        canonical_id = id_text.rsplit("/", 1)[-1]

    return {
        "arxiv-id": canonical_id,
        "title": title or canonical_id,
        "abstract": summary or "Abstract unavailable.",
        "authors": authors,
        "source-url": f"https://arxiv.org/abs/{canonical_id}",
        "pdf-url": f"https://arxiv.org/pdf/{canonical_id}.pdf",
    }


def format_authors(authors: list[str]) -> str:
    if not authors:
        return "## Authors\n- Unknown\n"
    author_lines = "\n".join(f"- {author}" for author in authors)
    return f"## Authors\n{author_lines}\n"


def write_binary(path: pathlib.Path, content: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)


def classify_source(source_ref: str, title: str, text: str) -> str:
    lowered = f"{source_ref}\n{title}\n{text[:4000]}".lower()
    if "arxiv" in lowered or source_ref.lower().endswith(".pdf"):
        return "paper"
    if (
        "speaker" in lowered
        or "发言人" in lowered
        or "主持人" in lowered
        or "采访" in lowered
        or re.search(r"^[A-Z][A-Za-z0-9 _-]{1,30}:", text, re.MULTILINE)
        or re.search(r"^[\u4e00-\u9fffA-Za-z0-9 _-]{1,20}[：:]", text, re.MULTILINE)
    ):
        return "transcript"
    if "conversation" in lowered or "chatgpt" in lowered or "对话" in lowered or "聊天" in lowered:
        return "conversation"
    return "article"


def runtime_bin(name: str) -> pathlib.Path:
    return SKILL_DIR / ".runtime" / "node_modules" / ".bin" / name


def command_version(command: list[str]) -> Optional[str]:
    try:
        result = subprocess.run(
            command,
            text=True,
            capture_output=True,
            check=False,
        )
    except OSError:
        return None
    if result.returncode != 0:
        return None
    output = (result.stdout or result.stderr).strip()
    return output.splitlines()[0] if output else None


def module_available(name: str) -> bool:
    return importlib.util.find_spec(name) is not None


def doctor_payload(base_root: pathlib.Path) -> dict[str, object]:
    active = detect_active_wiki(pathlib.Path.cwd())
    qmd_path = runtime_bin("qmd")
    marp_path = runtime_bin("marp")
    read_paper_path = SCRIPT_DIR / "read_paper.py"
    return {
        "base_root": str(base_root),
        "base_root_exists": base_root.exists(),
        "active_wiki": str(active) if active else None,
        "python": {
            "path": sys.executable,
            "version": sys.version.split()[0],
        },
        "git": {
            "path": shutil.which("git"),
            "version": command_version(["git", "--version"]),
        },
        "node": {
            "path": shutil.which("node"),
            "version": command_version(["node", "--version"]),
        },
        "npm": {
            "path": shutil.which("npm"),
            "version": command_version(["npm", "--version"]),
        },
        "qmd": {
            "path": str(qmd_path),
            "installed": qmd_path.exists(),
        },
        "marp": {
            "path": str(marp_path),
            "installed": marp_path.exists(),
            "version": command_version([str(marp_path), "--version"]) if marp_path.exists() else None,
        },
        "read_paper": {
            "path": str(read_paper_path),
            "installed": read_paper_path.exists(),
        },
        "pdf_readers": {
            "pymupdf4llm": module_available("pymupdf4llm"),
            "pymupdf": module_available("fitz"),
            "pypdf": module_available("pypdf"),
        },
        "available_wikis": [str(path) for path in list_wikis(base_root)],
    }


def render_doctor_text(payload: dict[str, object]) -> str:
    lines = [
        "LLM Wiki Doctor",
        f"base_root: {payload['base_root']}",
        f"base_root_exists: {payload['base_root_exists']}",
        f"active_wiki: {payload['active_wiki'] or '(none)'}",
    ]
    for key in ("python", "git", "node", "npm"):
        section = payload[key]
        assert isinstance(section, dict)
        lines.append(f"{key}: {section.get('path') or '(missing)'}")
        if section.get("version"):
            lines.append(f"{key}_version: {section['version']}")
    for key in ("qmd", "marp"):
        section = payload[key]
        assert isinstance(section, dict)
        lines.append(f"{key}: {'installed' if section.get('installed') else 'missing'}")
        lines.append(f"{key}_path: {section.get('path')}")
        if section.get("version"):
            lines.append(f"{key}_version: {section['version']}")
    read_paper = payload["read_paper"]
    assert isinstance(read_paper, dict)
    lines.append(f"read_paper: {'installed' if read_paper.get('installed') else 'missing'}")
    lines.append(f"read_paper_path: {read_paper.get('path')}")
    pdf_readers = payload["pdf_readers"]
    assert isinstance(pdf_readers, dict)
    for key, installed in pdf_readers.items():
        lines.append(f"{key}: {'installed' if installed else 'missing'}")
    wikis = payload["available_wikis"]
    assert isinstance(wikis, list)
    lines.append(f"available_wikis: {len(wikis)}")
    for path in wikis:
        lines.append(f"- {path}")
    return "\n".join(lines)


def bootstrap_deps() -> str:
    script = SCRIPT_DIR / "bootstrap_deps.sh"
    result = subprocess.run(
        ["bash", str(script)],
        text=True,
        capture_output=True,
        check=False,
    )
    if result.returncode != 0:
        raise SystemExit(result.stderr.strip() or result.stdout.strip())
    return result.stdout.strip() or "Dependencies bootstrapped."


def init_wiki(name: str, base_root: pathlib.Path, focus: Optional[str] = None, tags: Optional[list[str]] = None) -> str:
    wiki_root = base_root / slugify(name)
    if wiki_root.exists():
        raise SystemExit(f"Wiki '{wiki_root.name}' already exists at {wiki_root}")

    (wiki_root / "raw" / "articles").mkdir(parents=True, exist_ok=True)
    (wiki_root / "raw" / "attachments").mkdir(parents=True, exist_ok=True)
    (wiki_root / ".obsidian").mkdir(parents=True, exist_ok=True)
    (wiki_root / "wiki" / "concepts").mkdir(parents=True, exist_ok=True)
    (wiki_root / "wiki" / "people").mkdir(parents=True, exist_ok=True)
    (wiki_root / "wiki" / "sources").mkdir(parents=True, exist_ok=True)
    (wiki_root / "wiki" / "deep-dives").mkdir(parents=True, exist_ok=True)
    (wiki_root / "wiki" / "queries").mkdir(parents=True, exist_ok=True)
    (wiki_root / "outputs" / "reports").mkdir(parents=True, exist_ok=True)

    focus_text = focus or f"{wiki_root.name} research and related source material"
    default_tags = tags or [wiki_root.name, "research"]
    write_text(
        wiki_root / "CODEX.md",
        CODEX_TEMPLATE.format(name=wiki_root.name, focus=focus_text, tags=normalize_tag_list(default_tags)),
    )
    write_text(wiki_root / "wiki" / "index.md", INDEX_TEMPLATE.format(name=wiki_root.name, today=today()))
    write_text(wiki_root / "log.md", LOG_TEMPLATE.format(name=wiki_root.name, today=today()))
    write_text(wiki_root / ".gitignore", GITIGNORE_TEMPLATE)
    write_text(wiki_root / ".obsidian" / "graph.json", GRAPH_TEMPLATE)
    write_text(wiki_root / "qmd.yml", QMD_TEMPLATE.format(name=wiki_root.name))

    git_note = git_commit_if_possible(wiki_root, f"init: {wiki_root.name} wiki")
    return f"Initialized wiki at {wiki_root}\n{git_note}"


def path_within(path: pathlib.Path, ancestor: pathlib.Path) -> bool:
    try:
        path.resolve().relative_to(ancestor.resolve())
        return True
    except ValueError:
        return False


def relative_or_absolute(path: pathlib.Path, anchor: pathlib.Path) -> str:
    try:
        return str(path.relative_to(anchor))
    except ValueError:
        return str(path)


def create_source_manifest(
    *,
    wiki_root: pathlib.Path,
    title: str,
    source_type: str,
    source_url: str,
    body: str,
    slug_hint: str,
    authors: Optional[list[str]] = None,
    source_file: Optional[pathlib.Path] = None,
    pdf_url: Optional[str] = None,
) -> pathlib.Path:
    manifest_path = unique_path((wiki_root / "raw" / "articles") / f"{today()}-{safe_stem(slug_hint, title)}.md")
    metadata: dict[str, object] = {
        "date": today(),
        "source-type": source_type,
        "source-url": source_url,
        "title": title,
        "compiled": False,
    }
    if authors:
        metadata["authors"] = authors
    if pdf_url:
        metadata["pdf-url"] = pdf_url
    if source_file:
        metadata["source-file"] = relative_or_absolute(source_file, wiki_root)
    write_markdown(manifest_path, metadata, body)
    return manifest_path


def resolve_raw_manifest(wiki_root: pathlib.Path, source_ref: str) -> pathlib.Path:
    raw_dir = wiki_root / "raw" / "articles"
    candidates = []
    ref_path = pathlib.Path(source_ref).expanduser()
    if ref_path.is_absolute():
        candidates.append(ref_path)
    else:
        candidates.extend(
            [
                (pathlib.Path.cwd() / ref_path).resolve(),
                raw_dir / source_ref,
                raw_dir / f"{source_ref}.md",
            ]
        )
    for candidate in candidates:
        if candidate.exists():
            return candidate.resolve()

    matches = sorted(raw_dir.glob(f"*{source_ref}*.md"))
    if len(matches) == 1:
        return matches[0].resolve()
    if matches:
        joined = "\n".join(f"- {match}" for match in matches)
        raise SystemExit(f"Multiple raw manifests matched '{source_ref}':\n{joined}")
    raise SystemExit(f"Raw manifest not found: {source_ref}")


def normalize_compiled_page_ref(page_ref: str) -> str:
    normalized = page_ref.strip()
    if normalized.startswith("[[") and normalized.endswith("]]"):
        normalized = normalized[2:-2]
    if "|" in normalized:
        normalized = normalized.split("|", 1)[0]
    if "/" in normalized:
        normalized = pathlib.Path(normalized).stem
    return normalized.replace(".md", "").strip()


def mark_compiled(wiki_root: pathlib.Path, source_ref: str, pages: list[str]) -> str:
    manifest_path = resolve_raw_manifest(wiki_root, source_ref)
    metadata, body = split_frontmatter(read_local_text(manifest_path))
    if not metadata:
        raise SystemExit(f"{manifest_path} does not contain frontmatter")

    normalized_pages = [normalize_compiled_page_ref(page) for page in pages if page.strip()]
    metadata["compiled"] = True
    metadata["compiled-at"] = today()
    metadata["compiled-to"] = normalized_pages
    write_markdown(manifest_path, metadata, body)
    append_log(
        wiki_root,
        "compile",
        manifest_path.stem,
        f"Marked {manifest_path.relative_to(wiki_root)} compiled to {', '.join(normalized_pages)}.",
    )
    git_note = git_commit_if_possible(wiki_root, f"compile: {manifest_path.stem}")
    return f"Updated compile status for {manifest_path}\n{git_note}"


def ingest_source(source: str, wiki_root: pathlib.Path) -> str:
    raw_articles = wiki_root / "raw" / "articles"
    raw_attachments = wiki_root / "raw" / "attachments"

    parsed = urllib.parse.urlparse(source)
    if parsed.scheme in {"http", "https"}:
        arxiv_id = parse_arxiv_id(source)
        if arxiv_id:
            metadata = fetch_arxiv_metadata(arxiv_id)
            pdf_filename = f"{today()}-{safe_stem(str(metadata['arxiv-id']), str(metadata['title']))}.pdf"
            pdf_dest = unique_path(raw_attachments / pdf_filename)
            pdf_bytes, _ = download_bytes(str(metadata["pdf-url"]))
            write_binary(pdf_dest, pdf_bytes)

            manifest_body = "\n".join(
                [
                    f"# {metadata['title']}",
                    "",
                    format_authors(list(metadata["authors"])),
                    "## Abstract",
                    str(metadata["abstract"]),
                    "",
                    "## Raw File",
                    f"- {relative_or_absolute(pdf_dest, wiki_root)}",
                ]
            )
            manifest_path = create_source_manifest(
                wiki_root=wiki_root,
                title=str(metadata["title"]),
                source_type="paper",
                source_url=str(metadata["source-url"]),
                body=manifest_body,
                slug_hint=str(metadata["arxiv-id"]),
                authors=list(metadata["authors"]),
                source_file=pdf_dest,
                pdf_url=str(metadata["pdf-url"]),
            )
            append_log(
                wiki_root,
                "ingest",
                str(metadata["title"]),
                f"Saved PDF to {pdf_dest.relative_to(wiki_root)} and manifest to {manifest_path.relative_to(wiki_root)}.",
            )
            git_note = git_commit_if_possible(wiki_root, f"ingest: {manifest_path.stem}")
            return f"Saved arXiv PDF to {pdf_dest}\nSaved source manifest to {manifest_path}\n{git_note}"

        if parsed.path.lower().endswith(".pdf"):
            title = title_from_filename(pathlib.Path(parsed.path).stem or "paper")
            pdf_filename = f"{today()}-{safe_stem(title)}.pdf"
            pdf_dest = unique_path(raw_attachments / pdf_filename)
            pdf_bytes, _ = download_bytes(source)
            write_binary(pdf_dest, pdf_bytes)
            manifest_body = "\n".join(
                [
                    f"# {title}",
                    "",
                    "## Raw File",
                    f"- {relative_or_absolute(pdf_dest, wiki_root)}",
                    "",
                    "## Notes",
                    "Original PDF saved from URL.",
                ]
            )
            manifest_path = create_source_manifest(
                wiki_root=wiki_root,
                title=title,
                source_type="paper",
                source_url=source,
                body=manifest_body,
                slug_hint=title,
                source_file=pdf_dest,
                pdf_url=source,
            )
            append_log(
                wiki_root,
                "ingest",
                title,
                f"Saved PDF to {pdf_dest.relative_to(wiki_root)} and manifest to {manifest_path.relative_to(wiki_root)}.",
            )
            git_note = git_commit_if_possible(wiki_root, f"ingest: {manifest_path.stem}")
            return f"Saved PDF to {pdf_dest}\nSaved source manifest to {manifest_path}\n{git_note}"

        try:
            title, body = fetch_url(source)
        except urllib.error.URLError as exc:
            raise SystemExit(f"Failed to fetch {source}: {exc}") from exc

        content_type = classify_source(source, title, body)
        cleaned_body = "\n".join(
            [
                f"# {title}",
                "",
                "## Source",
                f"- {source}",
                "",
                "## Content",
                body.strip(),
            ]
        )
        manifest_path = create_source_manifest(
            wiki_root=wiki_root,
            title=title,
            source_type=content_type,
            source_url=source,
            body=cleaned_body,
            slug_hint=title,
        )
        append_log(wiki_root, "ingest", title, f"Saved URL source to {manifest_path.relative_to(wiki_root)}.")
        git_note = git_commit_if_possible(wiki_root, f"ingest: {manifest_path.stem}")
        return f"Saved URL source to {manifest_path}\n{git_note}"

    local = pathlib.Path(source).expanduser()
    if not local.is_absolute():
        local = (pathlib.Path.cwd() / local).resolve()
    if not local.exists():
        raise SystemExit(f"Source path does not exist: {local}")

    if path_within(local, wiki_root / "raw"):
        title = local.stem
        append_log(wiki_root, "ingest", title, f"Registered existing raw source at {local.relative_to(wiki_root)}.")
        git_note = git_commit_if_possible(wiki_root, f"ingest: {slugify(title)}")
        return f"Source already lives inside raw/: {local}\n{git_note}"

    mime, _ = mimetypes.guess_type(str(local))
    is_text_like = bool(mime and (mime.startswith("text/") or mime in {"application/json", "application/xml"})) or local.suffix.lower() in {
        ".md",
        ".txt",
        ".json",
        ".csv",
        ".html",
    }

    if is_text_like:
        body = read_local_text(local)
        title = infer_title_from_text(body, local.stem.replace("-", " ").title())
        manifest_body = "\n".join(
            [
                f"# {title}",
                "",
                "## Source",
                f"- {local}",
                "",
                "## Content",
                body.rstrip(),
            ]
        )
        manifest_path = create_source_manifest(
            wiki_root=wiki_root,
            title=title,
            source_type=classify_source(str(local), title, body),
            source_url=str(local),
            body=manifest_body,
            slug_hint=title,
        )
        append_log(wiki_root, "ingest", title, f"Saved local source to {manifest_path.relative_to(wiki_root)}.")
        git_note = git_commit_if_possible(wiki_root, f"ingest: {manifest_path.stem}")
        return f"Saved local source to {manifest_path}\n{git_note}"

    dest = unique_path(raw_attachments / local.name)
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(local, dest)

    if local.suffix.lower() == ".pdf":
        title = title_from_filename(local.stem)
        manifest_body = "\n".join(
            [
                f"# {title}",
                "",
                "## Raw File",
                f"- {relative_or_absolute(dest, wiki_root)}",
                "",
                "## Notes",
                "Original PDF saved from local filesystem.",
            ]
        )
        manifest_path = create_source_manifest(
            wiki_root=wiki_root,
            title=title,
            source_type="paper",
            source_url=str(local),
            body=manifest_body,
            slug_hint=title,
            source_file=dest,
        )
        append_log(
            wiki_root,
            "ingest",
            title,
            f"Copied PDF to {dest.relative_to(wiki_root)} and manifest to {manifest_path.relative_to(wiki_root)}.",
        )
        git_note = git_commit_if_possible(wiki_root, f"ingest: {manifest_path.stem}")
        return f"Copied PDF to {dest}\nSaved source manifest to {manifest_path}\n{git_note}"

    append_log(wiki_root, "ingest", local.name, f"Copied binary attachment to {dest.relative_to(wiki_root)}.")
    git_note = git_commit_if_possible(wiki_root, f"ingest: {slugify(local.stem)}")
    return f"Copied binary attachment to {dest}\n{git_note}"


def lint_wiki(wiki_root: pathlib.Path, preferred_language: str | None = None) -> str:
    lint_script = SCRIPT_DIR / "lint_wiki.py"
    command = [sys.executable, str(lint_script), str(wiki_root)]
    if preferred_language:
        command.extend(["--preferred-language", preferred_language])
    result = subprocess.run(command, text=True, capture_output=True, check=False)
    if result.returncode != 0:
        raise SystemExit(result.stderr.strip() or result.stdout.strip())

    report = wiki_root / "outputs" / "reports" / f"{today()}-lint.md"
    issue_lines = [line for line in result.stdout.strip().splitlines() if line and not line.startswith("Total:")]
    issue_count = 0 if issue_lines == ["OK: No issues found"] else len(issue_lines)

    report_body = "\n".join(
        [
            f"# Lint Report - {today()}",
            "",
            f"**Wiki:** {wiki_root.name}",
            f"**Issues found:** {issue_count}",
            "",
            "## Issues",
            "```text",
            result.stdout.strip(),
            "```",
            "",
            "## Next Steps",
            "- Fix dead links or create missing pages.",
            "- Add inbound links to orphan pages or merge truly redundant pages.",
            "- Review stale pages, missing sections, misplaced page types, and any raw sources that are still uncompiled.",
            "- Keep deep dives in `wiki/deep-dives/`, source summaries in `wiki/sources/`, and formulas in markdown math rather than code fences.",
        ]
    )
    write_text(report, report_body + "\n")
    append_log(wiki_root, "lint", wiki_root.name, f"Linted wiki and wrote {report.relative_to(wiki_root)}.")
    git_note = git_commit_if_possible(wiki_root, f"lint: {today()}")
    return f"{result.stdout.strip()}\n\nReport: {report}\n{git_note}"


def remove_wiki(name: str, base_root: pathlib.Path, yes: bool) -> str:
    if not yes:
        raise SystemExit("Refusing to remove wiki without --yes")
    wiki_root = base_root / name
    if not wiki_root.exists():
        wiki_root = base_root / slugify(name)
    if not wiki_root.exists():
        raise SystemExit(f"Wiki '{name}' does not exist under {base_root}")

    repo_probe = run_git(["git", "-C", str(wiki_root), "rev-parse", "--show-toplevel"], wiki_root)
    if repo_probe.returncode == 0:
        repo_root = pathlib.Path(repo_probe.stdout.strip())
        relpath = pathlib.Path(os.path.relpath(wiki_root, repo_root))
        rm_result = run_git(["git", "-C", str(repo_root), "rm", "-r", str(relpath)], repo_root)
        if rm_result.returncode == 0:
            commit_note = git_commit_if_possible(repo_root, f"remove: {wiki_root.name} wiki", stage=False)
            return f"Removed wiki from git repo: {wiki_root}\n{commit_note}"

    shutil.rmtree(wiki_root)
    return f"Removed wiki from filesystem: {wiki_root}"


def cmd_list(base_root: pathlib.Path) -> str:
    wikis = list_wikis(base_root)
    if not wikis:
        return f"No wikis found under {base_root}"
    return "\n".join(str(path) for path in wikis)


def cmd_detect(base_root: pathlib.Path, explicit: Optional[str]) -> str:
    wiki = resolve_active_wiki(base_root, explicit)
    schema = find_schema_file(wiki)
    payload = {
        "wiki_root": str(wiki),
        "schema_file": str(schema) if schema else None,
        "wiki_dir": str(wiki / "wiki"),
    }
    return json.dumps(payload, indent=2, ensure_ascii=False)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Codex helper for llm-wiki.")
    parser.add_argument("--base-root", help="Override the base root that contains wiki folders")

    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("list", help="List available wikis")
    subparsers.add_parser("detect", help="Detect the active wiki from cwd")
    doctor_parser = subparsers.add_parser("doctor", help="Inspect environment, wiki discovery, and optional dependencies")
    doctor_parser.add_argument("--json", action="store_true", help="Emit machine-readable JSON")
    subparsers.add_parser("bootstrap-deps", help="Install optional qmd and Marp runtime dependencies")

    init_parser = subparsers.add_parser("init", help="Initialize a new wiki")
    init_parser.add_argument("name", help="Wiki name")
    init_parser.add_argument("--focus", help="Short domain focus statement to seed CODEX.md")
    init_parser.add_argument(
        "--allow-custom-root",
        action="store_true",
        help="Allow init with a --base-root outside LLM_WIKI_ROOT or ~/workspace/LLM-Wikis.",
    )
    init_parser.add_argument(
        "--tags",
        nargs="+",
        help="Preferred top-level tags for this wiki, such as jepa world-models vision",
    )

    ingest_parser = subparsers.add_parser("ingest", help="Ingest a source into the active wiki")
    ingest_parser.add_argument("source", help="Path or URL to ingest")
    ingest_parser.add_argument("--wiki-root", help="Explicit wiki root")

    compile_parser = subparsers.add_parser("mark-compiled", help="Mark a raw manifest as compiled and record its wiki pages")
    compile_parser.add_argument("source", help="Raw manifest path, filename, or unique partial stem")
    compile_parser.add_argument("pages", nargs="+", help="Wiki page stems that were created from this source")
    compile_parser.add_argument("--wiki-root", help="Explicit wiki root")

    lint_parser = subparsers.add_parser("lint", help="Lint the active wiki")
    lint_parser.add_argument("--wiki-root", help="Explicit wiki root")
    lint_parser.add_argument(
        "--preferred-language",
        choices=("zh", "en"),
        help="Optionally check language-tagged durable pages against the user's preferred language",
    )

    remove_parser = subparsers.add_parser("remove", help="Remove a wiki")
    remove_parser.add_argument("name", help="Wiki name")
    remove_parser.add_argument("--yes", action="store_true", help="Actually remove the wiki")

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    base_root = resolve_base_root(args.base_root)

    if args.command == "list":
        print(cmd_list(base_root))
        return 0
    if args.command == "detect":
        print(cmd_detect(base_root, None))
        return 0
    if args.command == "doctor":
        payload = doctor_payload(base_root)
        if args.json:
            print(json.dumps(payload, indent=2, ensure_ascii=False))
        else:
            print(render_doctor_text(payload))
        return 0
    if args.command == "bootstrap-deps":
        print(bootstrap_deps())
        return 0
    if args.command == "init":
        validate_init_base_root(base_root, args.base_root, args.allow_custom_root)
        print(init_wiki(args.name, base_root, args.focus, args.tags))
        return 0
    if args.command == "ingest":
        wiki_root = resolve_active_wiki(base_root, args.wiki_root)
        print(ingest_source(args.source, wiki_root))
        return 0
    if args.command == "mark-compiled":
        wiki_root = resolve_active_wiki(base_root, args.wiki_root)
        print(mark_compiled(wiki_root, args.source, args.pages))
        return 0
    if args.command == "lint":
        wiki_root = resolve_active_wiki(base_root, args.wiki_root)
        print(lint_wiki(wiki_root, preferred_language=args.preferred_language))
        return 0
    if args.command == "remove":
        print(remove_wiki(args.name, base_root, args.yes))
        return 0

    parser.error(f"Unsupported command: {args.command}")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
