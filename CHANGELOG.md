# Changelog

## Unreleased

### Security

- TUI open (`o`, click): no longer hands files to the Windows file association (`.js` ran under Windows Script Host, `.bat`/`.lnk`/`.url` ran directly); text files open in Notepad, executables are revealed in Explorer, others are refused. Shared with the GUI in `rg_search_gui/open_helpers.py`
- VS Code is launched as `Code.exe`, not `bin\code.cmd` (cmd.exe parsed `&` in file names as a command separator, e.g. `a&calc.java`)
- Executables (`rg`, `grep`, VS Code, Notepad, Explorer) are looked up without the current directory (Windows `shutil.which` searched it first) and `rg` only as `.exe`
- Preview, file list, titles and `log_analyzer.py` replace terminal control characters with `�` (log lines could carry OSC 52 clipboard writes or screen-spoofing escape sequences)
- File names, queries and rg messages are shown as plain text, not Textual markup (a name with `[/]` crashed the full view)
- Preview highlight skips nested-quantifier regexes and scans at most 2,000 characters per line (Python `re` could hang where `rg` does not)
- `rg --no-config` (ignore `RIPGREP_CONFIG_PATH`, which can set `--pre`)
- Portable build: `.bat` runs `python.exe -I app\rg_launch.py` (`python -c` put the current directory first on `sys.path`); Python 3.12.8 -> 3.14.10; ssl, hashlib (OpenSSL) and sqlite removed; Python, ripgrep and all wheels pinned with SHA256

### Fixed

- File-name search on Windows with a regex ending in `$` (e.g. `Mapper\.xml$`) always came back empty: names were piped to `rg` with `\r\n` line endings
- Stop takes effect at once: a "file names only" search (GUI and TUI) and a TUI content search with no hits yet used to wait until `rg` finished on its own; the Python fallback kept walking folders until it found a matching file

### Changed

- CI runs the full test suite on Ubuntu and Windows for every pull request and push to `master`
- License is now MIT (`LICENSE` and README said PolyForm Noncommercial while `pyproject.toml` already said MIT)

### Added

- TUI "只查檔名（不查內容）" toggle and `-n` / `--name-only` (rg-code, rg-search-tui): lists files whose name matches without reading content, using `rg --files` with the include / exclude / folder settings; case, whole-word and regex apply to the name; mutually exclusive with 也比對檔名; remembered in settings
- File-name matching (both toggles) now runs through `rg` when available (same regex syntax as content search, no Python backtracking); the Python fallback rejects nested-quantifier regexes
- TUI preview reads at most 10,000 characters per line and stops after 2 MB of one line, so a binary or minified file listed by name cannot exhaust memory

- Terminal UI `rg-search-tui` (Textual) for large log folders: left search options, top-right file list, bottom-right hit preview
- Hit navigation across files (`n` / `N`, `]` / `[`), level filter (ERROR / ERROR+WARN), refine-in-results with exclusions, adjustable context, full-file view
- Open in VS Code at the hit line, copy hit with context, export filtered hits, search history
- `tui` optional dependency, `run_rg_search_tui.bat` launcher, and TUI tests
- GUI "也比對檔名" option in Settings: files whose name matches the query are listed even when their content has no hit (shown as 檔名 in the hit column, preview shows the file head)
- TUI layout: search box at the top of the right pane with a one-line scope summary; left pane holds settings only (情境 presets 查 log / 查 SQL / 查 Java / 自訂, folders, patterns, toggles incl. 也比對檔名), toggled with F4 / Ctrl+B and hidden after each search; settings remembered in `~/.rg_search_tui/settings.json`; `-p log|sql|java`; ERROR/WARN level bar only in the log preset
- TUI F6 layouts (預覽在上 default / 標準 / 左右 / 專注預覽 / 清單為主), file list sized to its rows, status moved under the search box, filter bar shows only non-default settings, footer lists n/N/o/y/F4/F6, focus moves to the file list after a search, welcome hint before the first search, dim folder + bold file name, quieter scrollbars
- Docs: stress test report (`docs/zh-TW/stress-test.md`) and no-install Windows guide (`docs/zh-TW/portable-windows.md`)
- `tools/build_portable.py`: builds a no-install Windows folder (embedded Python 3.14 + textual + rg.exe + `rg-code.bat` / `rg-log.bat` / `rg-search-tui.bat`); copy the folder to a machine with no Python and no network
- TUI "整字比對" toggle (`rg --word-regexp`; Python fallback too): USER_ID no longer matches USER_ID_OLD; highlight follows
- TUI preview of a MyBatis mapper `.xml` hit shows the whole `<select|insert|update|delete|sql id="…">` block and `namespace.id` in the title
- `rg-code` default preset 查 Code (`*.js;*.jsp;*.java;*.xml;*.sql`, also match file names); `-p code`
- TUI: clicking a file name in the file list opens the file (VS Code at the first hit, otherwise the system default app)
- `rg-log` (green bars, log presets, ERROR/WARN levels, newest-first sort) and `rg-code` (cyan bars, SQL/Java presets, 也比對檔名, 預覽在上) entry points sharing one TUI and search core, each with its own settings file; `run_rg_log.bat` / `run_rg_code.bat`
- Performance (stress-tested up to 50,000 files): rg output is parsed as plain text (`--null --stats`) instead of `--json` (about 2x faster on huge result sets); 也比對檔名 uses `rg --files` instead of a Python directory walk (1.8 s -> 0.4 s at 50k files); results stop at 200,000 hits with a warning to narrow the search (was 41 s / 2.6 GB for 8.6M hits, now 0.5 s / 80 MB); `tools/stress_gen.py` and `tools/stress_bench.py` reproduce the tests

## 0.1.0 - 2026-03-31

Initial public MVP packaging.

### Added

- Windows desktop search GUI built with Python and Tkinter
- `rg` engine detection with live version display
- In-app `winget` installation flow for `ripgrep`
- Live install log window for the `rg` setup workflow
- Traditional Chinese companion README

### Changed

- Extracted ripgrep installation workflow into `installer_service.py`
- Improved repository packaging for public release
- Removed generated cache files from the public artifact set
