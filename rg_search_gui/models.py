"""Shared data models for RG Search GUI."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class SearchOptions:
    folders: list[Path]
    include_patterns: list[str]
    exclude_patterns: list[str]
    text: str
    recursive: bool
    case_sensitive: bool
    use_regex: bool
    encoding: str
    max_file_size_mb: int
    # 勾選後，檔名含關鍵字的檔案即使內容沒命中也列出。
    match_filename: bool = False
    # 只查檔名：不讀檔案內容，只列出檔名符合關鍵字的檔案（與 match_filename 擇一）。
    filename_only: bool = False
    # 整字比對（rg --word-regexp）：搜 USER_ID 不會命中 USER_ID_OLD。
    whole_word: bool = False
    # 命中總筆數上限；超過就停止並提示縮小條件（0 = 不限制）。
    max_hits: int = 200_000


@dataclass
class SearchHit:
    line_number: int
    content: str


@dataclass
class SearchFileResult:
    source_folder: Path
    relative_path: str
    full_path: Path
    hits: list[SearchHit] = field(default_factory=list)
    name_match: bool = False


@dataclass
class ContextLine:
    line_number: int
    content: str
    is_hit: bool = False


@dataclass
class EngineInfo:
    executable: str | None
    label: str
    version: str = ""
