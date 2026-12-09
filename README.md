# RG Search GUI

![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![Search ripgrep](https://img.shields.io/badge/Search-ripgrep-C62828)
![GUI Tkinter](https://img.shields.io/badge/GUI-Tkinter-1f6feb)
![TUI Textual (optional)](https://img.shields.io/badge/TUI-Textual%20%28optional%29-5A4FCF)
![Build PyInstaller (optional)](https://img.shields.io/badge/Build-PyInstaller%20%28optional%29-4B8BBE)
![Tests unittest](https://img.shields.io/badge/Tests-unittest-brightgreen)
![Windows 10 | 11](https://img.shields.io/badge/Windows-10%20%7C%2011-0078D6?logo=windows&logoColor=white)
![License MIT](https://img.shields.io/badge/License-MIT-yellow)

**技術標籤：** `Python 3.10+` `ripgrep` `Tkinter` `Textual` `Rich` `grep / Python fallback` `Streaming results` `Log analyzer` `PyInstaller` `unittest` `Windows` `MIT`

> A practical Windows desktop search GUI powered by `ripgrep`.
> Search multiple folders, filter files, stream results, and preview matches without living in the terminal.

Maintained by `Javalight`.
This project is an independent GUI tool and is not affiliated with or endorsed by the `ripgrep` project.

## Traditional Chinese Quick Start

If you prefer Traditional Chinese documentation, start here:

- Overview: [docs/zh-TW/README.md](docs/zh-TW/README.md)
- User manual: [docs/zh-TW/usage-guide.md](docs/zh-TW/usage-guide.md)

Quick launch on Windows:

```text
run_rg_search_gui.bat
```

Or launch by module:

```bash
python -m rg_search_gui
```

Quick links:
- [User guide](docs/user-guide.md)
- [Traditional Chinese guide](docs/zh-TW/README.md)
- [Traditional Chinese user manual](docs/zh-TW/usage-guide.md)

## Preview

![UI design preview](docs/assets/preview.svg)

*Obsidian-themed three-panel layout: search sidebar on the left, matched files in the middle, and syntax-highlighted code preview on the right.*


## Why It Exists

RG Search GUI is for developers who want `rg`-style search speed with a repeatable desktop workflow.
It is built for the common cases where opening a GUI is faster than rebuilding the same terminal command over and over.

## Highlights

- Search across multiple folders
- Include / exclude file patterns
- Case-sensitive and regex search
- Optional "Also match file names" so files whose name contains the keyword are listed even when their content has no hit
- TUI "只查檔名" (file names only, `-n`): lists files whose name matches without reading any content; case, whole-word and regex apply to the name
- Stream results while searching
- Preview hits with lightweight syntax highlighting
- VS Code-inspired split layout with a dedicated left search sidebar
- Auto-detect `rg` on Windows
- Prompt to install `rg` with live `winget` logs when it is missing
- Use a portable Windows launcher that does not hardcode a local Python path

## Quick Start

### Option 1: Installed command

```bash
pip install -e .
rg-search-gui
```

### Option 2: Module launch

```bash
python -m rg_search_gui
```

### Option 3: Windows launcher

Run `run_rg_search_gui.bat`.
The launcher tries `py` first, then `python` from `PATH`.

## Terminal UI (TUI)

Prefer staying in the terminal? The TUI uses the same search engine with a keyboard-driven layout built on [Textual](https://textual.textualize.io/). It comes as two commands that share one codebase and differ only in presets, defaults and bar colour:

| Command | For | Bars | Defaults |
|---|---|---|---|
| `rg-log` | log folders | green | `*.log`, ERROR/WARN level filter, newest files first |
| `rg-code` | Java / SQL source | cyan | Code preset (`*.js;*.jsp;*.java;*.xml;*.sql`), also match file names, whole-word toggle, mapper `.xml` hits show the whole `<select id>` block with `namespace.id`, preview-on-top layout |
| `rg-search-tui` | everything | default | all presets |

Layout: the search box is at the top of the right pane with a one-line scope summary; the left pane only holds settings (preset, folders, include / exclude, toggles) and folds with `F4` (it also folds after each search and remembers its state). `F6` cycles five layouts: preview on top (default for `rg-code`), standard, side by side, focus on preview, list only. Click a file name in the list to open it (VS Code at the first hit; without VS Code, text files open in Notepad and executables are only revealed in Explorer, never run).

The TUI tops out at 200,000 hits per search and shows a warning when it stops; narrow the folder, file type or keyword.

![rg-code](docs/assets/tui-rg-code.png)
![rg-log](docs/assets/tui-rg-log.png)

```bash
pip install -e .[tui]
rg-log D:\logs -q timeout
rg-code D:\src -q POLICY_MAIN -p code
# or on Windows: run_rg_log.bat / run_rg_code.bat / run_rg_search_tui.bat
```

| Key | Action |
|---|---|
| `Enter` (search box) | Search · `↑` / `↓` recalls the last 20 searches |
| `n` / `N` | Next / previous hit, continuing across files |
| `o` / `y` | Open in VS Code at the line / copy hit with context |
| `/` | Back to the search box |
| `F4` | Show / hide the settings pane |
| `F6` | Cycle layouts |
| `]` / `[` | Next / previous file |
| `1` / `2` / `0` | Only ERROR / ERROR+WARN / all levels (log preset only) |
| `f` | Refine within results: space-separated words, `-word` excludes |
| `+` / `-` | Context lines: 0, 2, 5, 10, 20 |
| `Enter` (file list) | Full view: the source file centered on the hit (Esc to return) |
| `s` | Sort files by hits, name, or modified time |
| `e` | Export filtered hits to `.log` |
| `Esc` | Stop the search |
| `Ctrl+B` / `?` | Toggle sidebar / show all keys |

Without `rg` the TUI falls back to the Python search (about 4 s for 50,000 files). With `-e Auto` (default), Big5 / cp950 files are detected for preview, and Chinese queries are also searched as Big5.

### Performance

Measured with `rg` on a 4-core machine, simulated source trees of 1,000 to 50,000 files (java, jsp, mapper xml, sql, a tenth of the java files in cp950): a rare keyword takes 0.01 s at 1,000 files and 0.23 s at 50,000; a Chinese keyword 0.02 s and 0.37 s; matching file names adds 0.44 s at 50,000 files. `tools/stress_gen.py` and `tools/stress_bench.py` reproduce the numbers. Full tables (TUI end to end, whole-word, Python fallback) are in the [stress test report](docs/zh-TW/stress-test.md); for machines where nothing can be installed see the [no-install Windows build](docs/zh-TW/portable-windows.md) (`tools/build_portable.py`).

## Good Fit

- Search across project folders without opening a terminal every time
- Inspect logs and config files quickly
- Scan multiple script directories for a keyword or regex
- Review matched lines with context before opening the file

## Requirements

- Python 3.10+
- Windows is the primary target environment
- `ripgrep` is recommended for the best performance

## Project Status

- Public MVP
- Windows-first
- Source-first release
- `.exe` release can be added later

## Repository Layout

```text
.
├─ rg_search_gui/
│  ├─ __init__.py
│  ├─ __main__.py
│  ├─ engine_detection.py
│  ├─ installer_service.py
│  ├─ main.py
│  ├─ models.py
│  ├─ search_helpers.py
│  ├─ search_service.py
│  ├─ settings_service.py
│  ├─ tui.py
│  ├─ tui_main.py
│  └─ ui.py
├─ tools/
│  ├─ stress_gen.py
│  └─ stress_bench.py
├─ docs/
│  ├─ assets/
│  │  ├─ search-result.png
│  │  ├─ search-settings-dialog.png
│  │  ├─ settings-menu.png
│  │  ├─ tui-preview.png
│  │  ├─ tui-rg-code.png
│  │  ├─ tui-rg-log.png
│  │  └─ tui-simplified.png
│  ├─ maintainers/
│  │  ├─ github-topics.md
│  │  └─ release-template.md
│  ├─ user-guide.md
│  └─ zh-TW/
│     ├─ README.md
│     ├─ rg-search-gui-spec.md
│     └─ usage-guide.md
├─ README.md
├─ CHANGELOG.md
├─ CONTRIBUTING.md
├─ LICENSE
├─ pyproject.toml
├─ run_rg_search_gui.bat
├─ run_rg_search_tui.bat
├─ run_rg_log.bat
└─ run_rg_code.bat
```

## Module Guide

- `run_rg_search_gui.bat`: Windows launcher that starts the app with `py` or `python` from `PATH`
- `rg_search_gui/__main__.py`: module entry point for `python -m rg_search_gui`
- `rg_search_gui/main.py`: lightweight app launcher that calls the Tkinter UI entry
- `run_rg_search_tui.bat`: Windows launcher for the terminal UI (installs `textual` on first run if missing)
- `run_rg_log.bat` / `run_rg_code.bat`: Windows launchers for `rg-log` / `rg-code`
- `rg_search_gui/tui_main.py`: command-line entries for `rg-search-tui`, `rg-log` and `rg-code` (folders, `-q`, `-g`, `-x`, `-p`, `-e`)
- `tools/stress_gen.py`, `tools/stress_bench.py`: generate a simulated source tree of N files and time one search
- `rg_search_gui/tui.py`: Textual terminal UI reusing `search_service.py`
- `rg_search_gui/ui.py`: Tkinter UI, search workflow coordination, preview rendering, and user actions
- `rg_search_gui/models.py`: shared data models for search options, hits, results, context lines, and engine info
- `rg_search_gui/search_service.py`: search execution with `rg`, `grep`, and Python fallback helpers
- `rg_search_gui/search_helpers.py`: filtering, sorting, preview context, match spans, and lightweight syntax highlight helpers
- `rg_search_gui/engine_detection.py`: detect the available search engine executable and version
- `rg_search_gui/installer_service.py`: Windows `winget` install flow for `ripgrep`
- `rg_search_gui/settings_service.py`: load and save persisted user settings

## Search Flow

1. Start the app with `run_rg_search_gui.bat`, `python -m rg_search_gui`, or the installed `rg-search-gui` command.
2. The UI loads persisted settings and detects whether `rg`, `grep`, or no engine is available.
3. The user selects folders and enters the search text from the left `搜尋` tab, then switches to the left `設定` tab if regex, encoding, preview theme, or file size limits need adjustment.
4. The UI builds a `SearchOptions` payload and starts the search in a background thread so the window stays responsive.
5. `search_service.py` runs `rg` (plain-text output with `--null --stats`) when available, or falls back to `grep` / Python helpers, then streams grouped matches back to the UI. It stops at 200,000 hits (`SearchOptions.max_hits`) and reports a warning. When "Also match file names" is on, it adds name-only matches using `rg --files`; with "file names only" it skips the content search. File names are matched by piping them to `rg` (same regex syntax as the content search, linear time), or by Python `re` when `rg` is missing.
6. The UI refreshes the upper-right file list, lower-right preview panel, filters, and summary fields while the search is running and after it completes.

## Packaging Notes

For a public MVP, keep the repository source-first.
Do not ship `__pycache__` or `*.pyc` files.
If you later want a broader non-technical audience, add a GitHub Release with a Windows `.exe` build.

## Additional Docs

- User guide: [docs/user-guide.md](docs/user-guide.md)
- Traditional Chinese guide: [docs/zh-TW/README.md](docs/zh-TW/README.md)
- Traditional Chinese user manual: [docs/zh-TW/usage-guide.md](docs/zh-TW/usage-guide.md)
- Historical source bundle / reference notes: [docs/zh-TW/rg-search-gui-spec.md](docs/zh-TW/rg-search-gui-spec.md)
- Maintainer notes: [docs/maintainers/](docs/maintainers/)

## License

[MIT](LICENSE) — 可自由使用、修改、散布（含商業用途），需保留版權與授權聲明。免安裝包內含的第三方軟體（Python、textual、rich、ripgrep 等）授權見包內 `THIRD_PARTY_NOTICES.txt`。

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for the minimal contribution workflow.
