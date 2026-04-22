#!/usr/bin/env python3
"""Extract structured reading material from a paper PDF or raw manifest."""

from __future__ import annotations

import argparse
import importlib.util
import json
import pathlib
import re
import sys
from typing import Iterable, Sequence

SCHEMA_FILENAMES = ("CODEX.md", "CLAUDE.md")
FRONTMATTER_BLOCK_RE = re.compile(r"\A---\n(.*?)\n---\n?", re.DOTALL)
DISPLAY_MATH_RE = re.compile(r"\$\$(.*?)\$\$", re.DOTALL)


def read_text(path: pathlib.Path) -> str:
    return path.read_text(encoding="utf-8")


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


def find_wiki_root(start: pathlib.Path) -> pathlib.Path | None:
    current = start.resolve()
    for candidate in (current, *current.parents):
        if (candidate / "wiki").is_dir() and any((candidate / name).exists() for name in SCHEMA_FILENAMES):
            return candidate
    return None


def resolve_pdf_path(source: str) -> dict[str, str]:
    input_path = pathlib.Path(source).expanduser().resolve()
    if not input_path.exists():
        raise SystemExit(f"Source does not exist: {input_path}")

    if input_path.suffix.lower() == ".pdf":
        return {
            "input_path": str(input_path),
            "pdf_path": str(input_path),
            "title": input_path.stem,
            "manifest_path": "",
        }

    if input_path.suffix.lower() != ".md":
        raise SystemExit("Source must be a PDF or a raw manifest markdown file.")

    metadata, _ = split_frontmatter(read_text(input_path))
    source_file = metadata.get("source-file")
    if not source_file:
        raise SystemExit(f"Manifest is missing source-file: {input_path}")

    wiki_root = find_wiki_root(input_path.parent)
    if wiki_root is not None:
        pdf_path = (wiki_root / str(source_file)).resolve()
    else:
        pdf_path = (input_path.parent / str(source_file)).resolve()
    if not pdf_path.exists():
        raise SystemExit(f"Resolved PDF path does not exist: {pdf_path}")

    return {
        "input_path": str(input_path),
        "pdf_path": str(pdf_path),
        "title": str(metadata.get("title", pdf_path.stem)),
        "manifest_path": str(input_path),
    }


def parse_page_spec(spec: str | None, page_count: int) -> list[int] | None:
    if not spec:
        return None
    pages: set[int] = set()
    for chunk in spec.split(","):
        part = chunk.strip()
        if not part:
            continue
        if "-" in part:
            start_raw, end_raw = part.split("-", 1)
            start = int(start_raw)
            end = int(end_raw)
            if start > end:
                start, end = end, start
            for page in range(start, end + 1):
                if 1 <= page <= page_count:
                    pages.add(page - 1)
        else:
            page = int(part)
            if 1 <= page <= page_count:
                pages.add(page - 1)
    return sorted(pages)


def module_available(name: str) -> bool:
    return importlib.util.find_spec(name) is not None


def count_pages(pdf_path: pathlib.Path) -> int:
    if module_available("fitz"):
        import fitz

        with fitz.open(pdf_path) as doc:
            return doc.page_count
    if module_available("pypdf"):
        from pypdf import PdfReader

        return len(PdfReader(str(pdf_path)).pages)
    raise SystemExit("No supported PDF reader found. Install pymupdf or pypdf.")


def extract_markdown(pdf_path: pathlib.Path, pages: list[int] | None) -> tuple[str, str]:
    if module_available("pymupdf4llm"):
        import pymupdf4llm

        markdown = pymupdf4llm.to_markdown(str(pdf_path), pages=pages)
        return markdown, "pymupdf4llm"

    if module_available("fitz"):
        import fitz

        chunks: list[str] = []
        with fitz.open(pdf_path) as doc:
            selected = pages if pages is not None else list(range(doc.page_count))
            for index in selected:
                text = doc[index].get_text("text").strip()
                if not text:
                    continue
                chunks.append(f"## Page {index + 1}\n\n{text}\n")
        return "\n".join(chunks).strip() + "\n", "pymupdf"

    if module_available("pypdf"):
        from pypdf import PdfReader

        reader = PdfReader(str(pdf_path))
        chunks = []
        selected = pages if pages is not None else list(range(len(reader.pages)))
        for index in selected:
            text = (reader.pages[index].extract_text() or "").strip()
            if not text:
                continue
            chunks.append(f"## Page {index + 1}\n\n{text}\n")
        return "\n".join(chunks).strip() + "\n", "pypdf"

    raise SystemExit("No supported PDF reader found. Install pymupdf4llm, pymupdf, or pypdf.")


def looks_like_heading(line: str) -> bool:
    stripped = line.strip()
    if not stripped:
        return False
    if stripped.startswith("#"):
        return True
    if re.match(r"^\*\*[0-9]+(\.[0-9]+)*\s+.+\*\*$", stripped):
        return True
    if re.match(r"^[0-9]+(\.[0-9]+)*\s+[A-Z][A-Za-z0-9 ,:;()/-]{3,}$", stripped):
        return True
    return False


def normalize_heading(line: str) -> str:
    stripped = line.strip()
    stripped = stripped.lstrip("#").strip()
    if stripped.startswith("**") and stripped.endswith("**"):
        stripped = stripped.strip("*").strip()
    return re.sub(r"\s+", " ", stripped)


def extract_sections(markdown: str) -> list[str]:
    seen: set[str] = set()
    sections: list[str] = []
    for line in markdown.splitlines():
        if looks_like_heading(line):
            heading = normalize_heading(line)
            if heading and heading not in seen:
                seen.add(heading)
                sections.append(heading)
    return sections


def looks_like_equation_line(line: str) -> bool:
    stripped = line.strip()
    if len(stripped) < 8:
        return False
    equation_tokens = ("argmin", "minimize", "=", "\\", "_", "^", "∥", "∆", "sg(", "MAD", "mathcal")
    token_hits = sum(1 for token in equation_tokens if token in stripped)
    return token_hits >= 2


def extract_equation_candidates(markdown: str, max_items: int) -> list[str]:
    candidates: list[str] = []
    seen: set[str] = set()

    for block in DISPLAY_MATH_RE.findall(markdown):
        cleaned = block.strip()
        if cleaned and cleaned not in seen:
            seen.add(cleaned)
            candidates.append(cleaned)
            if len(candidates) >= max_items:
                return candidates

    lines = markdown.splitlines()
    for index, line in enumerate(lines):
        if not looks_like_equation_line(line):
            continue
        snippet_lines = [
            item.strip()
            for item in lines[max(0, index - 1) : min(len(lines), index + 3)]
            if item.strip()
        ]
        snippet = "\n".join(snippet_lines)
        if snippet and snippet not in seen:
            seen.add(snippet)
            candidates.append(snippet)
            if len(candidates) >= max_items:
                break
    return candidates


def render_outline(title: str, source_pdf: pathlib.Path, engine: str, page_count: int, pages: Sequence[int] | None, sections: Sequence[str], equations: Sequence[str]) -> str:
    lines = [
        "Paper Reader",
        f"title: {title}",
        f"pdf: {source_pdf}",
        f"engine: {engine}",
        f"page_count: {page_count}",
        f"pages: {', '.join(str(page + 1) for page in pages) if pages is not None else 'all'}",
        "",
        "Sections:",
    ]
    for heading in sections:
        lines.append(f"- {heading}")
    lines.extend(["", "Equation candidates:"])
    for item in equations:
        lines.append("- " + item.replace("\n", " | "))
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description="Extract structured reading material from a paper PDF or raw manifest.")
    parser.add_argument("source", help="Path to a PDF or raw manifest markdown file")
    parser.add_argument("--pages", help="1-based page selection, e.g. 1-3,5,8-10")
    parser.add_argument("--format", choices=("markdown", "outline", "json"), default="outline")
    parser.add_argument("--output", help="Optional output path; defaults to stdout")
    parser.add_argument("--max-equations", type=int, default=20, help="Maximum number of equation candidates to emit")
    parser.add_argument("--include-markdown", action="store_true", help="Include extracted markdown in JSON output")
    args = parser.parse_args()

    resolved = resolve_pdf_path(args.source)
    pdf_path = pathlib.Path(resolved["pdf_path"])
    title = resolved["title"]
    page_count = count_pages(pdf_path)
    pages = parse_page_spec(args.pages, page_count)
    markdown, engine = extract_markdown(pdf_path, pages)
    sections = extract_sections(markdown)
    equations = extract_equation_candidates(markdown, args.max_equations)

    if args.format == "markdown":
        output_text = markdown
    elif args.format == "outline":
        output_text = render_outline(title, pdf_path, engine, page_count, pages, sections, equations)
    else:
        payload: dict[str, object] = {
            "title": title,
            "input_path": resolved["input_path"],
            "manifest_path": resolved["manifest_path"] or None,
            "pdf_path": str(pdf_path),
            "engine": engine,
            "page_count": page_count,
            "pages": [page + 1 for page in pages] if pages is not None else None,
            "sections": sections,
            "equation_candidates": equations,
        }
        if args.include_markdown:
            payload["markdown"] = markdown
        output_text = json.dumps(payload, indent=2, ensure_ascii=False) + "\n"

    if args.output:
        output_path = pathlib.Path(args.output).expanduser().resolve()
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(output_text, encoding="utf-8")
    else:
        sys.stdout.write(output_text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
