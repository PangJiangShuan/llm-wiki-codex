#!/usr/bin/env python3
"""Deterministic lint checks for llm-wiki."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import pathlib
import re
import sys
from typing import Dict, Iterable, List, Tuple

WIKILINK_RE = re.compile(r"\[\[([^\]|]+)(?:\|[^\]]+)?\]\]")
INDEX_ENTRY_RE = re.compile(r"- \[\[([^\]]+)\]\]")
DATE_RE = re.compile(r"^date:\s*([0-9]{4}-[0-9]{2}-[0-9]{2})\s*$", re.MULTILINE)
STATUS_RE = re.compile(r"^status:\s*(.+?)\s*$", re.MULTILINE)
HTML_COMMENT_RE = re.compile(r"<!--.*?-->", re.DOTALL)
FRONTMATTER_BLOCK_RE = re.compile(r"\A---\n(.*?)\n---\n?", re.DOTALL)
CODE_FENCE_RE = re.compile(r"```(?:[^\n]*)\n(.*?)```", re.DOTALL)
TYPE_DIRECTORY_MAP = {
    "concept": "concepts",
    "person": "people",
    "source-summary": "sources",
    "deep-dive": "deep-dives",
    "query-output": "queries",
}
LANGUAGE_SUFFIX_MAP = {"zh": ".zh", "en": ".en"}
DISALLOWED_MATH_DELIMITERS = (r"\(", r"\)", r"\[", r"\]")


def find_md_files(root_dir: pathlib.Path) -> tuple[Dict[str, pathlib.Path], Dict[str, List[pathlib.Path]]]:
    files: Dict[str, pathlib.Path] = {}
    duplicates: Dict[str, List[pathlib.Path]] = {}
    for root, _, filenames in os.walk(root_dir):
        for filename in filenames:
            if filename.endswith(".md"):
                path = pathlib.Path(root) / filename
                stem = path.stem
                if stem in files:
                    duplicates.setdefault(stem, [files[stem]]).append(path)
                else:
                    files[stem] = path
    return files, duplicates


def find_raw_manifests(raw_articles_dir: pathlib.Path) -> List[pathlib.Path]:
    if not raw_articles_dir.is_dir():
        return []
    return sorted(path for path in raw_articles_dir.iterdir() if path.is_file() and path.suffix == ".md")


def read_text(path: pathlib.Path) -> str:
    return path.read_text(encoding="utf-8")


def strip_comments(text: str) -> str:
    return HTML_COMMENT_RE.sub("", text)


def extract_links(text: str) -> List[str]:
    return WIKILINK_RE.findall(strip_comments(text))


def parse_index_entries(index_path: pathlib.Path) -> List[str]:
    if not index_path.exists():
        return []
    return INDEX_ENTRY_RE.findall(strip_comments(read_text(index_path)))


def parse_date(text: str) -> dt.date | None:
    match = DATE_RE.search(text)
    if not match:
        return None
    try:
        return dt.date.fromisoformat(match.group(1))
    except ValueError:
        return None


def parse_status(text: str) -> str | None:
    match = STATUS_RE.search(text)
    if not match:
        return None
    return match.group(1).strip().lower()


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
    metadata: dict[str, object] = {}
    for line in match.group(1).splitlines():
        if not line.strip() or ":" not in line:
            continue
        key, raw = line.split(":", 1)
        metadata[key.strip()] = parse_frontmatter_value(raw.strip())
    return metadata, text[match.end():]


def normalize_page_ref(value: str) -> str:
    normalized = value.strip()
    if normalized.startswith("[[") and normalized.endswith("]]"):
        normalized = normalized[2:-2]
    if "|" in normalized:
        normalized = normalized.split("|", 1)[0]
    return normalized.replace(".md", "").strip()


def normalize_language(value: object) -> str | None:
    if value is None:
        return None
    text = str(value).strip().lower()
    return text or None


def expected_directory_for_type(page_type: str | None) -> str | None:
    if not page_type:
        return None
    return TYPE_DIRECTORY_MAP.get(page_type.strip().lower())


def looks_like_math_fence(content: str) -> bool:
    stripped = content.strip()
    if not stripped:
        return False
    score = 0
    tokens = ("\\math", "\\frac", "\\hat", "\\sum", "\\theta", "\\phi", "\\|", "argmin", "minimize", "=", "_", "^")
    for token in tokens:
        if token in stripped:
            score += 1
    return score >= 2


def resolve_wiki_root(input_path: pathlib.Path) -> pathlib.Path:
    resolved = input_path.expanduser().resolve()
    if (resolved / "wiki").is_dir():
        return resolved
    if resolved.name == "wiki" and resolved.is_dir():
        return resolved.parent
    raise FileNotFoundError(f"{resolved} is not a wiki root or wiki/ directory")


def lint(wiki_root: pathlib.Path, preferred_language: str | None = None) -> Tuple[List[dict], Dict[str, pathlib.Path]]:
    wiki_dir = wiki_root / "wiki"
    if not wiki_dir.is_dir():
        raise FileNotFoundError(f"{wiki_dir} is not a directory")

    files, duplicates = find_md_files(wiki_dir)
    inbound = {slug: set() for slug in files}
    issues: List[dict] = []

    for stem, paths in sorted(duplicates.items()):
        issues.append(
            {
                "type": "DUPLICATE_SLUG",
                "file": "wiki",
                "detail": f"{stem}: " + ", ".join(str(path.relative_to(wiki_root)) for path in paths),
            }
        )

    for slug, path in files.items():
        text = read_text(path)
        metadata, _ = split_frontmatter(text)
        page_type = str(metadata.get("type", "")).strip().lower() or None
        expected_dir = expected_directory_for_type(page_type)
        if expected_dir and path.parent.name != expected_dir:
            issues.append(
                {
                    "type": "WRONG_DIRECTORY",
                    "file": str(path.relative_to(wiki_root)),
                    "detail": f"type={page_type} should live under wiki/{expected_dir}/",
                }
            )
        for target in extract_links(text):
            normalized = target.strip()
            matches = [candidate for candidate in files if candidate.lower() == normalized.lower()]
            if not matches:
                issues.append(
                    {
                        "type": "DEAD_LINK",
                        "file": str(path.relative_to(wiki_root)),
                        "detail": f"[[{target}]]",
                    }
                )
            else:
                for match in matches:
                    inbound[match].add(slug)

    today = dt.date.today()
    for slug, path in files.items():
        if slug == "index" or path.parent.name == "queries":
            continue
        relpath = str(path.relative_to(wiki_root))
        text = read_text(path)
        metadata, _ = split_frontmatter(text)
        page_type = str(metadata.get("type", "")).strip().lower() or None
        if not inbound.get(slug):
            issues.append({"type": "ORPHAN", "file": relpath, "detail": "no inbound wikilinks"})

        if page_type == "concept" and "## Counter-Arguments and Gaps" not in text:
            issues.append(
                {
                    "type": "MISSING_SECTION",
                    "file": relpath,
                        "detail": "missing 'Counter-Arguments and Gaps'",
                    }
                )

        if page_type == "source-summary":
            if "source-url" not in metadata:
                issues.append({"type": "MISSING_METADATA", "file": relpath, "detail": "missing source-url"})
            if "source-file" not in metadata:
                issues.append({"type": "MISSING_METADATA", "file": relpath, "detail": "missing source-file"})

        if page_type == "deep-dive":
            if "source-page" not in metadata:
                issues.append({"type": "MISSING_METADATA", "file": relpath, "detail": "missing source-page"})
            else:
                source_page = normalize_page_ref(str(metadata["source-page"]))
                if source_page not in files:
                    issues.append(
                        {
                            "type": "MISSING_SOURCE_PAGE",
                            "file": relpath,
                            "detail": source_page,
                        }
                    )

            language = normalize_language(metadata.get("language"))
            if language in LANGUAGE_SUFFIX_MAP and not slug.endswith(LANGUAGE_SUFFIX_MAP[language]):
                issues.append(
                    {
                        "type": "LANGUAGE_SUFFIX_MISMATCH",
                        "file": relpath,
                        "detail": f"language={language} but filename stem does not end with {LANGUAGE_SUFFIX_MAP[language]}",
                    }
                )

            paired_with = metadata.get("paired-with")
            if paired_with:
                paired_slug = normalize_page_ref(str(paired_with))
                pair_path = files.get(paired_slug)
                if pair_path is None:
                    issues.append(
                        {
                            "type": "PAIRED_PAGE_MISSING",
                            "file": relpath,
                            "detail": paired_slug,
                        }
                    )
                else:
                    pair_meta, _ = split_frontmatter(read_text(pair_path))
                    reciprocal = normalize_page_ref(str(pair_meta.get("paired-with", ""))) if pair_meta.get("paired-with") else None
                    if reciprocal != slug:
                        issues.append(
                            {
                                "type": "PAIRING_NOT_RECIPROCAL",
                                "file": relpath,
                                "detail": paired_slug,
                            }
                        )
                    if pair_path.parent != path.parent:
                        issues.append(
                            {
                                "type": "PAIRING_DIRECTORY_MISMATCH",
                                "file": relpath,
                                "detail": f"{paired_slug} lives in {pair_path.parent.relative_to(wiki_root)}",
                            }
                        )
                    pair_language = normalize_language(pair_meta.get("language"))
                    if language in LANGUAGE_SUFFIX_MAP and pair_language == language:
                        issues.append(
                            {
                                "type": "PAIRING_LANGUAGE_MISMATCH",
                                "file": relpath,
                                "detail": f"{slug} and {paired_slug} use the same language={language}",
                            }
                        )

            for delimiter in DISALLOWED_MATH_DELIMITERS:
                if delimiter in text:
                    issues.append(
                        {
                            "type": "DISALLOWED_MATH_DELIMITER",
                            "file": relpath,
                            "detail": delimiter,
                        }
                    )
                    break

            for fence in CODE_FENCE_RE.findall(text):
                if looks_like_math_fence(fence):
                    issues.append(
                        {
                            "type": "MATH_IN_CODE_FENCE",
                            "file": relpath,
                            "detail": "use $...$ or $$...$$ instead of fenced code blocks for formulas",
                        }
                    )
                    break

        if preferred_language:
            language = normalize_language(metadata.get("language"))
            if page_type in {"concept", "person", "source-summary", "query-output"} and language and language != preferred_language:
                issues.append(
                    {
                        "type": "PREFERRED_LANGUAGE_MISMATCH",
                        "file": relpath,
                        "detail": f"language={language}, preferred={preferred_language}",
                    }
                )

        status = parse_status(text)
        created = parse_date(text)
        if status == "stale" and created:
            age_days = (today - created).days
            if age_days > 90:
                issues.append(
                    {
                        "type": "STALE_PAGE",
                        "file": relpath,
                        "detail": f"status=stale for {age_days} days",
                    }
                )

    index_entries = set(parse_index_entries(wiki_dir / "index.md"))
    actual_pages = {slug for slug in files if slug != "index"}
    for slug in sorted(actual_pages - index_entries):
        issues.append({"type": "INDEX_MISSING_ENTRY", "file": "wiki/index.md", "detail": slug})
    for slug in sorted(index_entries - actual_pages):
        issues.append({"type": "INDEX_DANGLING_ENTRY", "file": "wiki/index.md", "detail": slug})

    raw_manifests = find_raw_manifests(wiki_root / "raw" / "articles")
    for manifest in raw_manifests:
        metadata, _ = split_frontmatter(read_text(manifest))
        relpath = str(manifest.relative_to(wiki_root))
        compiled = bool(metadata.get("compiled", False))
        source_file = metadata.get("source-file")
        compiled_to = metadata.get("compiled-to", [])
        if isinstance(compiled_to, str):
            compiled_to = [compiled_to]
        elif not isinstance(compiled_to, list):
            compiled_to = []

        if source_file:
            candidate = wiki_root / str(source_file)
            if not candidate.exists():
                issues.append(
                    {
                        "type": "RAW_SOURCE_MISSING_FILE",
                        "file": relpath,
                        "detail": str(source_file),
                    }
                )

        if not compiled:
            issues.append(
                {
                    "type": "UNCOMPILED_RAW_SOURCE",
                    "file": relpath,
                    "detail": str(metadata.get("title", manifest.stem)),
                }
            )
        elif not compiled_to:
            issues.append(
                {
                    "type": "COMPILED_SOURCE_MISSING_TARGET",
                    "file": relpath,
                    "detail": "compiled=true but compiled-to is empty",
                }
            )

        for page_ref in compiled_to:
            normalized = normalize_page_ref(str(page_ref))
            if normalized and normalized not in files:
                issues.append(
                    {
                        "type": "COMPILED_TARGET_MISSING_PAGE",
                        "file": relpath,
                        "detail": normalized,
                    }
                )

    return issues, files


def print_text_report(issues: Iterable[dict]) -> None:
    issues = list(issues)
    if not issues:
        print("OK: No issues found")
        return
    for issue in issues:
        print(f"{issue['type']}: {issue['file']}: {issue['detail']}")
    print(f"\nTotal: {len(issues)} issue(s)")


def main() -> int:
    parser = argparse.ArgumentParser(description="Lint a wiki root or wiki/ directory.")
    parser.add_argument("path", help="Path to the wiki root or wiki/ directory")
    parser.add_argument("--json", action="store_true", help="Emit machine-readable JSON")
    parser.add_argument(
        "--preferred-language",
        choices=("zh", "en"),
        help="Optionally flag non-deep-dive pages that declare a language different from the user's preference",
    )
    args = parser.parse_args()

    try:
        wiki_root = resolve_wiki_root(pathlib.Path(args.path))
        issues, _ = lint(wiki_root, preferred_language=args.preferred_language)
    except FileNotFoundError as exc:
        print(str(exc), file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps({"wiki_root": str(wiki_root), "issues": issues}, indent=2))
    else:
        print_text_report(issues)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
