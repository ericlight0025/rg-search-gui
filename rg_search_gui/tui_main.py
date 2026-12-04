"""RG Search TUI 進入點。

- rg-search-tui：全部情境（原本的行為）
- rg-log：log 專用（ERROR/WARN 層級、依修改時間排序，綠色）
- rg-code：Java／SQL 專用（預覽在上、也比對檔名，青藍色）
三個指令共用同一個 TUI 與搜尋核心，只差模式。
"""

from __future__ import annotations

import argparse
import sys


PROGS = {"all": "rg-search-tui", "log": "rg-log", "code": "rg-code"}
DESCRIPTIONS = {
    "all": "用 ripgrep 搜尋大量 log 與程式碼的終端機介面。",
    "log": "用 ripgrep 搜尋大量 log 的終端機介面。",
    "code": "用 ripgrep 搜尋 Java／SQL 原始碼的終端機介面。",
}
PRESET_CHOICES = {"all": ["log", "sql", "java"], "log": ["log"], "code": ["code", "sql", "java"]}


def _build_parser(mode: str = "all") -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog=PROGS[mode], description=DESCRIPTIONS[mode])
    parser.add_argument("folders", nargs="*", default=None, help="要搜尋的資料夾，可給多個（預設：上次的設定，沒有就是目前資料夾）")
    parser.add_argument("-q", "--query", default="", help="開啟後直接搜尋這個關鍵字")
    parser.add_argument("-g", "--include", default=None, help="包含的檔案樣式，多個用 ; 分隔（預設：依情境，查 log 是 *.log）")
    parser.add_argument("-x", "--exclude", default=None, help="排除的檔案樣式，多個用 ; 分隔（預設：依情境，查 log 是 *.gz）")
    parser.add_argument("-p", "--preset", default=None, choices=PRESET_CHOICES[mode], help="情境（預設：上次的情境）")
    parser.add_argument("-e", "--encoding", default="Auto", help="檔案編碼：Auto、utf-8、big5 等（預設：Auto）")
    if mode != "log":
        parser.add_argument("-n", "--name-only", action="store_true", default=None,
                            help="只查檔名：不讀檔案內容，只列出檔名符合關鍵字的檔案")
    return parser


def main(argv: list[str] | None = None, mode: str = "all") -> int:
    args = _build_parser(mode).parse_args(argv)
    try:
        from rg_search_gui.tui import RgSearchTui
    except ImportError:
        print("缺少 textual 套件，請先執行：pip install -e .[tui]  （或 pip install textual）", file=sys.stderr)
        return 1
    app = RgSearchTui(
        folder=";".join(args.folders) if args.folders else None,
        query=args.query,
        include=args.include,
        exclude=args.exclude,
        encoding=args.encoding,
        auto_search=bool(args.query),
        preset={"log": "查 log", "code": "查 Code", "sql": "查 SQL", "java": "查 Java"}.get(args.preset or ""),
        mode=mode,
        filename_only=getattr(args, "name_only", None),
    )
    app.run()
    return 0


def main_log(argv: list[str] | None = None) -> int:
    return main(argv, mode="log")


def main_code(argv: list[str] | None = None) -> int:
    return main(argv, mode="code")


if __name__ == "__main__":
    raise SystemExit(main())
