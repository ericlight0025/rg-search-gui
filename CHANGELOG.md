# Changelog

## Unreleased

### Added

- Terminal UI `rg-search-tui` (Textual) for large log folders: left search options, top-right file list, bottom-right hit preview
- Hit navigation across files (`n` / `N`, `]` / `[`), level filter (ERROR / ERROR+WARN), refine-in-results with exclusions, adjustable context, full-file view
- Open in VS Code at the hit line, copy hit with context, export filtered hits, search history
- `tui` optional dependency, `run_rg_search_tui.bat` launcher, and TUI tests
- GUI "也比對檔名" option in Settings: files whose name matches the query are listed even when their content has no hit (shown as 檔名 in the hit column, preview shows the file head)
- TUI layout: search box at the top of the right pane with a one-line scope summary; left pane holds settings only (情境 presets 查 log / 查 SQL / 查 Java / 自訂, folders, patterns, toggles incl. 也比對檔名), toggled with F4 / Ctrl+B and hidden after each search; settings remembered in `~/.rg_search_tui/settings.json`; `-p log|sql|java`; ERROR/WARN level bar only in the log preset
- TUI F6 layouts (預覽在上 default / 標準 / 左右 / 專注預覽 / 清單為主), file list sized to its rows, status moved under the search box, filter bar shows only non-default settings, footer lists n/N/o/y/F4/F6, focus moves to the file list after a search, welcome hint before the first search, dim folder + bold file name, quieter scrollbars
- TUI: clicking a file name in the file list opens the file (VS Code at the first hit, otherwise the system default app)
- `rg-log` (amber bars, log presets, ERROR/WARN levels, newest-first sort) and `rg-code` (cyan bars, SQL/Java presets, 也比對檔名, 預覽在上) entry points sharing one TUI and search core, each with its own settings file; `run_rg_log.bat` / `run_rg_code.bat`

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
