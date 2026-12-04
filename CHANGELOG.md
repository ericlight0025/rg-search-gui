# Changelog

## Unreleased

### Added

- Terminal UI `rg-search-tui` (Textual) for large log folders: left search options, top-right file list, bottom-right hit preview
- Hit navigation across files (`n` / `N`, `]` / `[`), level filter (ERROR / ERROR+WARN), refine-in-results with exclusions, adjustable context, full-file view
- Open in VS Code at the hit line, copy hit with context, export filtered hits, search history
- `tui` optional dependency, `run_rg_search_tui.bat` launcher, and TUI tests
- GUI "也比對檔名" option in Settings: files whose name matches the query are listed even when their content has no hit (shown as 檔名 in the hit column, preview shows the file head)
- TUI 情境 (查 log / 查 SQL / 查 Java / 自訂) presets, collapsible 進階設定 (F4) that folds after each search, one-line scope summary, remembered settings in `~/.rg_search_tui/settings.json`, `-p log|sql|java`, and 也比對檔名 checkbox; the ERROR/WARN level bar only shows in the log preset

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
