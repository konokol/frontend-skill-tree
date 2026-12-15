#!/usr/bin/env python3
"""Report Markdown files that are not included in the MkDocs navigation."""

from pathlib import Path, PurePosixPath
from typing import Any

from mkdocs.config import load_config


ROOT = Path(__file__).resolve().parents[1]
DOCS_DIR = ROOT / "docs"


def collect_nav_files(node: Any) -> set[str]:
    """Collect Markdown paths from a nested MkDocs nav structure."""
    if isinstance(node, str):
        path = node.split("#", 1)[0]
        if path.lower().endswith(".md"):
            return {PurePosixPath(path).as_posix()}
        return set()

    if isinstance(node, list):
        result: set[str] = set()
        for item in node:
            result.update(collect_nav_files(item))
        return result

    if isinstance(node, dict):
        result: set[str] = set()
        for value in node.values():
            result.update(collect_nav_files(value))
        return result

    return set()


def main() -> int:
    config = load_config(config_file=str(ROOT / "mkdocs.yml"))
    nav_files = collect_nav_files(config["nav"])
    doc_files = {
        path.relative_to(DOCS_DIR).as_posix()
        for path in DOCS_DIR.rglob("*.md")
    }
    omitted_files = sorted(doc_files - nav_files)

    for path in omitted_files:
        print(
            f"::warning file=docs/{path},line=1,title=Navigation omission::"
            "This Markdown file is not included in mkdocs.yml nav."
        )

    print(f"Navigation check: {len(omitted_files)} file(s) omitted.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
