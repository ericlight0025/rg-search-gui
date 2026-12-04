"""Pure search and preview helpers for RG Search GUI."""

from __future__ import annotations

import fnmatch
import keyword
import os
import re
from collections.abc import Iterable
from pathlib import Path

from rg_search_gui.models import ContextLine, SearchFileResult, SearchHit
from rg_search_gui.privacy_helpers import display_root_label

_PY_KEYWORD_RE = re.compile(
    r"\b(" + "|".join(re.escape(w) for w in keyword.kwlist) + r")\b"
)

_C_LIKE_KEYWORDS = frozenset({
    "abstract", "async", "await", "bool", "boolean", "break", "byte", "case", "catch", "char",
    "class", "const", "continue", "decimal", "default", "do", "double", "else", "enum", "extends",
    "false", "final", "finally", "float", "for", "function", "if", "implements", "import", "int",
    "interface", "let", "long", "namespace", "native", "new", "null", "package", "private",
    "protected", "public", "record", "return", "short", "static", "string", "super", "switch",
    "this", "throw", "throws", "true", "try", "using", "var", "void", "while",
})
_C_LIKE_KEYWORD_RE = re.compile(
    r"\b(" + "|".join(re.escape(w) for w in sorted(_C_LIKE_KEYWORDS)) + r")\b"
)

_SQL_KEYWORDS = frozenset({
    "all", "alter", "and", "as", "begin", "by", "case", "commit", "create", "delete", "distinct",
    "drop", "else", "end", "from", "group", "having", "index", "inner", "insert", "into", "is",
    "join", "left", "not", "null", "on", "or", "order", "outer", "right", "rollback", "select",
    "set", "table", "then", "top", "union", "update", "view", "when", "where",
})
_SQL_KEYWORD_RE = re.compile(
    r"\b(" + "|".join(re.escape(w) for w in sorted(_SQL_KEYWORDS)) + r")\b",
    re.IGNORECASE,
)


# 終端機控制字元（保留 Tab）。檔案內容或檔名裡的 ESC 序列若原樣送到終端機，
# 可以改剪貼簿（OSC 52）、改標題、移動游標偽造畫面；顯示前一律換成 �（長度不變，標色位置不受影響）。
_CONTROL_CHARS_RE = re.compile(r"[\x00-\x08\x0a-\x1f\x7f-\x9f]")


def strip_control_chars(text: str) -> str:
    return _CONTROL_CHARS_RE.sub("\ufffd", text)


# 預覽標色用 Python re 重跑查詢；rg 是線性引擎，同一個 regex 在 Python 可能回溯爆炸，卡住畫面。
# 只掃每行前段，並略過「量詞群組裡又有量詞」這類典型會爆的寫法（例如 (\w+\s?)+$）。
_MAX_REGEX_SPAN_CHARS = 2000
_NESTED_QUANTIFIER_RE = re.compile(r"\((?:[^()\\]|\\.)*(?:[+*]|\{\d*,)(?:[^()\\]|\\.)*\)\s*(?:[+*]|\{\d*,)")


def regex_may_backtrack(pattern: str) -> bool:
    return bool(_NESTED_QUANTIFIER_RE.search(pattern))


def _split_patterns(raw_text: str) -> list[str]:
    normalized = raw_text.replace("\n", ";").replace(",", ";")
    return [part.strip() for part in normalized.split(";") if part.strip()]


def _parse_positive_int(raw_text: str, default: int, minimum: int = 1, maximum: int = 999) -> int:
    try:
        value = int(raw_text.strip())
    except (AttributeError, ValueError):
        return default
    return max(minimum, min(value, maximum))


def _matches_filter_text(candidate: str, filter_text: str) -> bool:
    normalized_filter = filter_text.strip().lower()
    if not normalized_filter:
        return True
    return normalized_filter in candidate.lower()


# 與 rg 端相同：* 與 *.* 代表全部檔案，包含沒有副檔名的 Makefile、LICENSE。
MATCH_ALL_INCLUDE_PATTERNS = {"*", "*.*"}


def _normalize_glob(pattern: str) -> str:
    return pattern.replace("\\", "/").strip()


def _matches_include(relative_path: str, name: str, patterns: Iterable[str]) -> bool:
    for pattern in patterns:
        normalized = _normalize_glob(pattern).lower()
        if normalized in MATCH_ALL_INCLUDE_PATTERNS:
            return True
        if fnmatch.fnmatchcase(name.lower(), normalized) or fnmatch.fnmatchcase(relative_path.lower(), normalized):
            return True
    return False


def _matches_exclude(relative_path: str, name: str, patterns: Iterable[str]) -> bool:
    wrapped_path = f"/{relative_path.lower()}/"
    for pattern in patterns:
        normalized = _normalize_glob(pattern).lower()
        if not normalized:
            continue
        if any(char in normalized for char in "*?[]"):
            if fnmatch.fnmatchcase(relative_path.lower(), normalized) or fnmatch.fnmatchcase(name.lower(), normalized):
                return True
        # 與 rg 的 !**/name 一致：只排除同名的資料夾或檔案，不做子字串比對（排除 test 不可連 latest.py 一起排除）。
        elif f"/{normalized.strip('/')}/" in wrapped_path:
            return True
    return False


def _dedupe_folders(folders: list[Path]) -> list[Path]:
    """移除重複或被其他根目錄包含的資料夾，同一個檔案只搜尋一次。"""
    keys = [os.path.normcase(os.path.abspath(folder)).rstrip("\\/") for folder in folders]
    kept: list[Path] = []
    for index, (folder, key) in enumerate(zip(folders, keys)):
        if key in keys[:index]:
            continue
        if any(key.startswith(other + os.sep) for other in keys if other != key):
            continue
        kept.append(folder)
    return kept


def _filter_file_results(
    results: list[SearchFileResult],
    filter_text: str,
    root_filter: str,
    extension_filter: str,
    min_hits: int,
    sort_mode: str,
) -> list[SearchFileResult]:
    filtered_results: list[SearchFileResult] = []
    for result in results:
        haystack = f"{result.full_path.name} {result.relative_path} {result.full_path}"
        if not _matches_filter_text(haystack, filter_text):
            continue
        if root_filter not in {"", "All"} and display_root_label(result.source_folder) != root_filter:
            continue
        suffix = result.full_path.suffix or "<none>"
        if extension_filter not in {"", "All"} and suffix != extension_filter:
            continue
        # 只有檔名命中（內容 0 筆）的檔案不受「最少命中」限制。
        if len(result.hits) < max(1, min_hits) and not (result.name_match and not result.hits):
            continue
        filtered_results.append(result)
    return _sorted_results(filtered_results, sort_mode)


def _unique_result_roots(results: list[SearchFileResult]) -> set[Path]:
    return {result.source_folder for result in results}


def _display_file_name(result: SearchFileResult, include_root: bool) -> str:
    name = Path(result.relative_path).name
    if include_root:
        return f"{display_root_label(result.source_folder)} / {name}"
    return name


def _build_context_lines(result: SearchFileResult, display_lines: int) -> list[ContextLine]:
    try:
        with result.full_path.open("r", encoding="utf-8", errors="replace") as file_handle:
            lines = file_handle.readlines()
    except Exception:
        lines = []
    return _build_context_lines_from_lines(lines, result.hits, display_lines)


def _build_context_lines_from_lines(lines: list[str], hits: list[SearchHit], display_lines: int) -> list[ContextLine]:
    total_lines = max(1, display_lines)
    lines_before = total_lines // 2
    lines_after = total_lines - lines_before - 1
    hit_lines = {int(hit.line_number) for hit in hits}
    if not hit_lines:
        # 只有檔名命中時沒有命中行，改顯示檔案開頭。
        return [
            ContextLine(line_number=index + 1, content=line.rstrip("\r\n"))
            for index, line in enumerate(lines[:total_lines])
        ]

    context_line_numbers: set[int] = set()
    for hit_line in hit_lines:
        start = max(1, hit_line - lines_before)
        end = hit_line + lines_after
        for line_number in range(start, end + 1):
            context_line_numbers.add(line_number)

    built_lines: list[ContextLine] = []
    for line_number in sorted(context_line_numbers):
        content = ""
        index = line_number - 1
        if 0 <= index < len(lines):
            content = lines[index].rstrip("\r\n")
        built_lines.append(ContextLine(line_number=line_number, content=content, is_hit=line_number in hit_lines))
    return built_lines


def _find_match_spans(content: str, query: str, case_sensitive: bool, use_regex: bool) -> list[tuple[int, int]]:
    if not content or not query:
        return []

    if use_regex:
        if regex_may_backtrack(query):
            return []
        try:
            flags = 0 if case_sensitive else re.IGNORECASE
            head = content[:_MAX_REGEX_SPAN_CHARS]
            return [(match.start(), match.end()) for match in re.finditer(query, head, flags)]
        except re.error:
            return []

    source = content if case_sensitive else content.lower()
    needle = query if case_sensitive else query.lower()
    spans: list[tuple[int, int]] = []
    start_index = 0
    while True:
        match_index = source.find(needle, start_index)
        if match_index == -1:
            break
        end_index = match_index + len(needle)
        spans.append((match_index, end_index))
        start_index = end_index if end_index > match_index else match_index + 1
    return spans


def _find_syntax_spans(content: str, suffix: str) -> list[tuple[str, int, int]]:
    if not content:
        return []

    spans: list[tuple[str, int, int]] = []
    if suffix == ".py":
        comment_match = re.search(r"#.*$", content)
        if comment_match:
            spans.append(("syntax_comment", comment_match.start(), comment_match.end()))
        for match in re.finditer(r"('([^'\\]|\\.)*'|\"([^\"\\]|\\.)*\")", content):
            spans.append(("syntax_string", match.start(), match.end()))
        for match in re.finditer(r"\b\d+(?:\.\d+)?\b", content):
            spans.append(("syntax_number", match.start(), match.end()))
        for match in _PY_KEYWORD_RE.finditer(content):
            spans.append(("syntax_keyword", match.start(), match.end()))
        return spans

    if suffix in {".java", ".js", ".ts", ".tsx", ".jsx", ".cs", ".cpp", ".c", ".h"}:
        comment_match = re.search(r"//.*$", content)
        if comment_match:
            spans.append(("syntax_comment", comment_match.start(), comment_match.end()))
        for match in re.finditer(r"('([^'\\]|\\.)*'|\"([^\"\\]|\\.)*\")", content):
            spans.append(("syntax_string", match.start(), match.end()))
        for match in re.finditer(r"\b\d+(?:\.\d+)?\b", content):
            spans.append(("syntax_number", match.start(), match.end()))
        for match in _C_LIKE_KEYWORD_RE.finditer(content):
            spans.append(("syntax_keyword", match.start(), match.end()))
        for match in re.finditer(r"\b[A-Z][A-Za-z0-9_]*\b", content):
            spans.append(("syntax_type", match.start(), match.end()))
        return spans

    if suffix in {".sql", ".ddl", ".dml"}:
        comment_match = re.search(r"--.*$", content)
        if comment_match:
            spans.append(("syntax_comment", comment_match.start(), comment_match.end()))
        for match in re.finditer(r"('([^'\\]|\\.)*')", content):
            spans.append(("syntax_string", match.start(), match.end()))
        for match in re.finditer(r"\b\d+(?:\.\d+)?\b", content):
            spans.append(("syntax_number", match.start(), match.end()))
        for match in _SQL_KEYWORD_RE.finditer(content):
            spans.append(("syntax_keyword", match.start(), match.end()))
        return spans

    return spans


def _clone_results(results: Iterable[SearchFileResult]) -> list[SearchFileResult]:
    cloned: list[SearchFileResult] = []
    for result in results:
        cloned.append(
            SearchFileResult(
                source_folder=result.source_folder,
                relative_path=result.relative_path,
                full_path=result.full_path,
                hits=list(result.hits),
                name_match=result.name_match,
            )
        )
    return cloned


def _sorted_results(results: Iterable[SearchFileResult], sort_mode: str) -> list[SearchFileResult]:
    materialized = list(results)
    if sort_mode == "Matches asc":
        materialized.sort(key=lambda item: (len(item.hits), item.full_path.name.lower()))
    elif sort_mode == "Name asc":
        materialized.sort(key=lambda item: (item.full_path.name.lower(), str(item.source_folder).lower()))
    elif sort_mode == "Name desc":
        materialized.sort(key=lambda item: (item.full_path.name.lower(), str(item.source_folder).lower()), reverse=True)
    elif sort_mode == "Root asc":
        materialized.sort(key=lambda item: (item.source_folder.name.lower(), item.full_path.name.lower()))
    else:
        materialized.sort(key=lambda item: (-len(item.hits), item.full_path.name.lower()))
    return materialized





_MAPPER_OPEN_RE = re.compile(r"<\s*(select|insert|update|delete|sql)\b[^>]*?\bid\s*=\s*[\"']([^\"']+)[\"']", re.IGNORECASE)
_MAPPER_NS_RE = re.compile(r"<\s*mapper\b[^>]*?\bnamespace\s*=\s*[\"']([^\"']+)[\"']", re.IGNORECASE)


def find_mapper_block(lines: list[str], line_number: int, max_lines: int = 300) -> tuple[int, int, str] | None:
    """MyBatis mapper：找出包住第 line_number 行的 <select|insert|update|delete|sql id="…"> 區塊。

    回傳 (起始行, 結束行, "namespace.id")（行號從 1 起算）；不在區塊內、或區塊超過 max_lines 行就回傳 None。
    """
    if not 1 <= line_number <= len(lines):
        return None
    start = None
    for n in range(line_number, max(0, line_number - max_lines), -1):
        text = lines[n - 1]
        match = _MAPPER_OPEN_RE.search(text)
        if match:
            start, tag, block_id = n, match.group(1).lower(), match.group(2)
            break
        if n != line_number and re.search(r"</\s*(select|insert|update|delete|sql)\s*>", text, re.IGNORECASE):
            return None  # 往上先遇到別的區塊結尾 → 命中行在區塊外
    if start is None:
        return None
    end = None
    close = re.compile(rf"</\s*{tag}\s*>", re.IGNORECASE)
    for n in range(start, min(len(lines), start + max_lines) + 1):
        if close.search(lines[n - 1]):
            end = n
            break
        if n == start and re.search(r"/\s*>\s*$", lines[n - 1]):
            end = n  # <select ... /> 自我結束
            break
    if end is None or end < line_number:
        return None
    namespace = ""
    for text in lines[:start]:
        ns = _MAPPER_NS_RE.search(text)
        if ns:
            namespace = ns.group(1)
            break
    return start, end, f"{namespace}.{block_id}" if namespace else block_id
