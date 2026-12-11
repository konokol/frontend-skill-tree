#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""从 LeetCode 中国站拉取题目，并生成项目统一格式的 Markdown。"""

from __future__ import annotations

import argparse
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

import requests


GRAPHQL_URL = "https://leetcode.cn/graphql/"
PROBLEMS_URL = "https://leetcode.cn/api/problems/all/"
PROJECT_ROOT = Path(__file__).resolve().parent.parent
LEETCODE_DIR = PROJECT_ROOT / "docs/pages/cs/algorithm/leetcode"

QUESTION_QUERY = """
query questionData($titleSlug: String!) {
  question(titleSlug: $titleSlug) {
    questionFrontendId
    titleSlug
    translatedTitle
    title
    difficulty
    translatedContent
    content
    isPaidOnly
  }
}
"""

DIFFICULTY_STYLE = {
    "EASY": ("Easy", "🟢", 1),
    "MEDIUM": ("Medium", "🟡", 3),
    "HARD": ("Hard", "🔴", 4),
}
SUPERSCRIPT_TRANSLATION = str.maketrans("0123456789+-", "⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻")
EXAMPLE_START = "\x00EXAMPLE_START\x00"
EXAMPLE_END = "\x00EXAMPLE_END\x00"
MARKDOWN_LINE_BREAK = "  "


class LeetCodeError(RuntimeError):
    """LeetCode 查询或数据转换失败。"""


class ProjectHTMLParser(HTMLParser):
    """把 LeetCode 题目 HTML 转换为项目使用的 Markdown。"""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self.pre_parts: list[str] | None = None
        self.links: list[str] = []
        self.lists: list[dict[str, Any]] = []
        self.skip_depth = 0
        self.table_rows: list[list[str]] | None = None
        self.table_row: list[str] | None = None
        self.table_cell: list[str] | None = None
        self.div_stack: list[bool] = []

    def _target(self) -> list[str]:
        if self.pre_parts is not None:
            return self.pre_parts
        if self.table_cell is not None:
            return self.table_cell
        return self.parts

    def _append(self, text: str) -> None:
        self._target().append(text)

    def _close_inline(self, marker: str) -> None:
        target = self._target()
        trailing_space = False
        if target and target[-1].endswith(" "):
            target[-1] = target[-1].rstrip(" ")
            trailing_space = True
        target.append(marker)
        if trailing_space:
            target.append(" ")

    def _ensure_newlines(self, count: int) -> None:
        if not self.parts:
            return
        if self.parts[-1].endswith((" ", "\t")):
            self.parts[-1] = self.parts[-1].rstrip(" \t")
        current = "".join(self.parts)
        missing = count - len(current) + len(current.rstrip("\n"))
        if missing > 0:
            self.parts.append("\n" * missing)

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = dict(attrs)
        if tag in {"script", "style"}:
            self.skip_depth += 1
            return
        if self.skip_depth:
            return

        if tag == "pre":
            self._ensure_newlines(2)
            self.pre_parts = []
        elif tag == "table":
            self._ensure_newlines(2)
            self.table_rows = []
        elif tag == "tr" and self.table_rows is not None:
            self.table_row = []
        elif tag in {"th", "td"} and self.table_row is not None:
            self.table_cell = []
        elif tag == "div":
            classes = (attributes.get("class") or "").split()
            is_example = "example-block" in classes
            self.div_stack.append(is_example)
            self._ensure_newlines(2)
            if is_example:
                self._append(f"{EXAMPLE_START}\n")
        elif tag == "p":
            self._ensure_newlines(2)
        elif tag == "br":
            self._append("\n")
        elif tag in {"strong", "b"}:
            self._append("**")
        elif tag in {"em", "i"}:
            self._append("_")
        elif tag == "code" and self.pre_parts is None:
            self._append("`")
        elif tag in {"sup", "sub"}:
            self._append(f"<{tag}>")
        elif tag in {"ul", "ol"}:
            self._ensure_newlines(2)
            self.lists.append({"tag": tag, "index": 0})
        elif tag == "li":
            self._ensure_newlines(1)
            indent = "  " * max(len(self.lists) - 1, 0)
            if self.lists and self.lists[-1]["tag"] == "ol":
                self.lists[-1]["index"] += 1
                marker = f"{self.lists[-1]['index']}. "
            else:
                marker = "- "
            self._append(f"{indent}{marker}")
        elif tag == "a":
            self.links.append(attributes.get("href") or "")
            self._append("[")
        elif tag == "img":
            src = attributes.get("src") or ""
            alt = attributes.get("alt") or "图片"
            self._append(f"![{alt}]({src})")

    def handle_endtag(self, tag: str) -> None:
        if tag in {"script", "style"}:
            self.skip_depth = max(self.skip_depth - 1, 0)
            return
        if self.skip_depth:
            return

        if tag == "pre" and self.pre_parts is not None:
            content = "".join(self.pre_parts).strip()
            self.pre_parts = None
            lines = [line.rstrip() for line in content.splitlines() if line.strip()]
            quoted = "\n".join(f"> {line}{MARKDOWN_LINE_BREAK}" for line in lines)
            self.parts.append(f"{quoted}\n\n")
        elif tag in {"th", "td"} and self.table_cell is not None:
            if self.table_row is not None:
                self.table_row.append("".join(self.table_cell).strip())
            self.table_cell = None
        elif tag == "tr" and self.table_row is not None:
            if self.table_rows is not None and self.table_row:
                self.table_rows.append(self.table_row)
            self.table_row = None
        elif tag == "table" and self.table_rows is not None:
            rows = self.table_rows
            self.table_rows = None
            if rows:
                width = max(len(row) for row in rows)
                normalized = [row + [""] * (width - len(row)) for row in rows]
                rendered = ["| " + " | ".join(row) + " |" for row in normalized]
                rendered.insert(1, "| " + " | ".join(["---"] * width) + " |")
                self.parts.append("\n".join(rendered) + "\n\n")
        elif tag == "div":
            is_example = self.div_stack.pop() if self.div_stack else False
            if is_example:
                self._ensure_newlines(1)
                self._append(EXAMPLE_END)
            self._ensure_newlines(2)
        elif tag == "p":
            self._ensure_newlines(2)
        elif tag in {"strong", "b"}:
            self._close_inline("**")
        elif tag in {"em", "i"}:
            self._close_inline("_")
        elif tag == "code" and self.pre_parts is None:
            self._close_inline("`")
        elif tag in {"sup", "sub"}:
            self._append(f"</{tag}>")
        elif tag in {"ul", "ol"}:
            if self.lists:
                self.lists.pop()
            self._ensure_newlines(2)
        elif tag == "li":
            self._ensure_newlines(1)
        elif tag == "a":
            href = self.links.pop() if self.links else ""
            self._append(f"]({href})")

    def handle_data(self, data: str) -> None:
        if self.skip_depth:
            return
        if self.pre_parts is not None:
            self.pre_parts.append(data)
            return

        text = re.sub(r"\s+", " ", data.replace("\xa0", " "))
        if text.strip():
            self._append(text)

    def markdown(self) -> str:
        result = "".join(self.parts)
        result = re.sub(r"(\S\*\*)(?=[_`])", r"\1 ", result)
        result = re.sub(r"(\*\*(?:输入|输出|解释)：\*\*)(?=\S)", r"\1 ", result)
        result = re.sub(
            rf"{re.escape(EXAMPLE_START)}\n?(.*?){re.escape(EXAMPLE_END)}",
            self._quote_example,
            result,
            flags=re.DOTALL,
        )
        result = re.sub(
            r"(?m)^(?!>\s)(\*\*(?:输入|输出|解释)[：:]\*\*.*)$",
            r"> \1  ",
            result,
        )
        result = re.sub(
            r"`([^`\n]+)`",
            lambda match: "`"
            + re.sub(
                r"<sup>([0-9+-]+)</sup>",
                lambda sup: sup.group(1).translate(SUPERSCRIPT_TRANSLATION),
                match.group(1),
            )
            + "`",
            result,
        )
        result = re.sub(r"\n{3,}", "\n\n", result)
        return result.strip()

    @staticmethod
    def _quote_example(match: re.Match[str]) -> str:
        lines = [line.rstrip() for line in match.group(1).strip().splitlines() if line.strip()]
        quoted = []
        for line in lines:
            if line.startswith(">"):
                quoted.append(f"{line}{MARKDOWN_LINE_BREAK}")
            else:
                quoted.append(f"> {line}{MARKDOWN_LINE_BREAK}")
        return "\n".join(quoted)


def graphql(session: requests.Session, query: str, variables: dict[str, Any]) -> dict[str, Any]:
    try:
        response = session.post(
            GRAPHQL_URL,
            json={"query": query, "variables": variables},
            timeout=20,
        )
        response.raise_for_status()
        payload = response.json()
    except (requests.RequestException, ValueError) as exc:
        raise LeetCodeError(f"请求 LeetCode 失败：{exc}") from exc

    if payload.get("errors"):
        message = payload["errors"][0].get("message", "未知 GraphQL 错误")
        raise LeetCodeError(f"LeetCode 接口返回错误：{message}")
    return payload["data"]


def find_title_slug(session: requests.Session, question_id: str) -> str:
    try:
        response = session.get(PROBLEMS_URL, timeout=30)
        response.raise_for_status()
        questions = response.json()["stat_status_pairs"]
    except (requests.RequestException, ValueError, KeyError) as exc:
        raise LeetCodeError(f"获取 LeetCode 题目列表失败：{exc}") from exc

    for item in questions:
        stat = item.get("stat", {})
        if str(stat.get("frontend_question_id", "")).strip() == question_id:
            return stat["question__title_slug"]
    raise LeetCodeError(f"没有找到题号 {question_id}")


def fetch_question(session: requests.Session, question_id: str) -> dict[str, Any]:
    title_slug = find_title_slug(session, question_id)
    data = graphql(session, QUESTION_QUERY, {"titleSlug": title_slug})
    question = data.get("question")
    if not question:
        raise LeetCodeError(f"无法获取题号 {question_id} 的详情")
    if str(question["questionFrontendId"]).strip() != question_id:
        raise LeetCodeError("题号与详情接口返回的数据不一致")
    return question


def html_to_markdown(content: str) -> str:
    parser = ProjectHTMLParser()
    parser.feed(content)
    parser.close()
    return parser.markdown()


def build_markdown(question: dict[str, Any], language: str, stars: int | None) -> str:
    difficulty_key = str(question["difficulty"]).upper()
    if difficulty_key not in DIFFICULTY_STYLE:
        raise LeetCodeError(f"未知难度：{question['difficulty']}")
    difficulty, color, default_stars = DIFFICULTY_STYLE[difficulty_key]

    content = question.get("translatedContent") or question.get("content")
    if not content:
        paid_hint = "，该题可能需要 LeetCode 会员权限" if question.get("isPaidOnly") else ""
        raise LeetCodeError(f"题目描述为空{paid_hint}")

    question_id = question["questionFrontendId"]
    title = question.get("translatedTitle") or question["title"]
    title_slug = question["titleSlug"]
    star_text = "⭐" * (stars if stars is not None else default_stars)
    description = html_to_markdown(content)

    return f"""---

## [{question_id}. {title}](https://leetcode.cn/problems/{title_slug})

难度: {color} {difficulty} {star_text}

{description}

**解法一** 

<!-- 在此填写解题思路 -->

时间复杂度：O($$){MARKDOWN_LINE_BREAK}
空间复杂度：O($$){MARKDOWN_LINE_BREAK}

<details>
<summary>代码</summary>

```{language}
// 在此粘贴代码
```

</details>
"""


def resolve_output(name: str) -> Path:
    candidate = Path(name)
    if candidate.parent == Path("."):
        candidate = LEETCODE_DIR / candidate
    elif not candidate.is_absolute():
        candidate = PROJECT_ROOT / candidate
    candidate = candidate.resolve()

    try:
        candidate.relative_to(LEETCODE_DIR.resolve())
    except ValueError as exc:
        raise LeetCodeError(f"输出文件必须位于 {LEETCODE_DIR}") from exc
    if not candidate.is_file():
        raise LeetCodeError(f"输出文件不存在：{candidate}")
    return candidate


def insert_markdown(
    path: Path,
    markdown: str,
    title_slug: str,
    question_id: str,
) -> None:
    original = path.read_text(encoding="utf-8")
    if re.search(rf"https://leetcode\.cn/problems/{re.escape(title_slug)}(?:[)/])", original):
        raise LeetCodeError(f"{path.name} 中已经存在该题")

    new_number = int(question_id)
    headings = list(re.finditer(r"(?m)^#{2,6}\s+\[(\d+)\.", original))
    following = next(
        (heading for heading in headings if int(heading.group(1)) > new_number),
        None,
    )
    if following:
        block = markdown.removeprefix("---\n\n").rstrip()
        content = (
            original[: following.start()]
            + block
            + "\n---\n\n"
            + original[following.start() :]
        )
        path.write_text(content, encoding="utf-8")
        return

    original = original.rstrip()
    if original.endswith("---"):
        block = markdown.removeprefix("---\n\n")
        content = f"{original}\n\n{block}"
    else:
        content = f"{original}\n{markdown}"
    path.write_text(content, encoding="utf-8")


def positive_question_id(value: str) -> str:
    if not value.isdigit() or int(value) <= 0:
        raise argparse.ArgumentTypeError("题号必须是正整数")
    return str(int(value))


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="按题号获取 LeetCode 题目，并生成项目格式的 Markdown。",
    )
    parser.add_argument("question_id", nargs="?", type=positive_question_id, help="LeetCode 题号")
    parser.add_argument(
        "-o",
        "--output",
        metavar="FILE",
        help="按题号插入 leetcode 目录下的文件；省略时输出到终端",
    )
    parser.add_argument(
        "-l",
        "--language",
        default="java",
        help="代码块语言，默认为 java",
    )
    parser.add_argument(
        "--stars",
        type=int,
        choices=range(1, 6),
        metavar="1-5",
        help="自定义星级；默认按照官方难度使用 1、2、3 星",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    question_id = args.question_id
    if question_id is None:
        if not sys.stdin.isatty():
            print("错误：请提供 LeetCode 题号", file=sys.stderr)
            return 2
        try:
            question_id = positive_question_id(input("LeetCode 题号：").strip())
        except (EOFError, KeyboardInterrupt):
            print(file=sys.stderr)
            return 130
        except argparse.ArgumentTypeError as exc:
            print(f"错误：{exc}", file=sys.stderr)
            return 2

    session = requests.Session()
    session.headers.update(
        {
            "Content-Type": "application/json",
            "Origin": "https://leetcode.cn",
            "Referer": "https://leetcode.cn/problemset/",
            "User-Agent": "frontend-skill-tree/leetcode-script",
        }
    )

    try:
        question = fetch_question(session, question_id)
        markdown = build_markdown(question, args.language, args.stars)
        if args.output:
            output = resolve_output(args.output)
            insert_markdown(output, markdown, question["titleSlug"], question_id)
            print(f"已将 {question_id}. {question.get('translatedTitle') or question['title']} 按题号写入 {output}")
        else:
            print(markdown, end="")
    except LeetCodeError as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
