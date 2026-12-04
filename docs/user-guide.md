# User Guide

This guide is for first-time users of `RG Search GUI`.
It focuses on startup, the first search, `rg` installation, and common troubleshooting.

## 1. Prerequisites

- Windows
- Python 3.10+
- `ripgrep (rg)` is recommended for the best search performance

## 2. Start the App

### Option 1: Windows launcher

Run:

```text
run_rg_search_gui.bat
```

The launcher does not depend on a hardcoded local Python path.
It tries `py` first, then `python` from `PATH`.

### Option 2: Run as a module

```bash
python -m rg_search_gui
```

### Option 3: Run after installation

```bash
pip install -e .
rg-search-gui
```

## 3. First Search

Recommended minimal validation:

1. Start the app
2. Stay on the left `搜尋` tab and add a small folder
3. Enter a clear keyword in the search text field
4. Click `開始搜尋`
5. Confirm that the upper-right panel shows matched files and the lower-right panel shows preview content

## 4. Main Fields

### Search text

The keyword or pattern to search for. This field is required.

### Root folders

The list of folders to search. Multiple folders are supported.

### Include Files

Limits which files are searched, for example:

```text
*.py;*.md
```

### Exclude Files

Excludes folders or files, for example:

```text
.git;node_modules;__pycache__
```

### Recursive

Search subfolders recursively.

### Case-sensitive

Enable case-sensitive matching.

### Regular Expression

Treat `Containing Text` as a regex pattern.

### Also match file names

Off by default. When on, files whose **name** contains the search text are listed even if their content has no hit. They show `檔名` in the hit column, ignore the minimum-hits filter, and the preview shows the top of the file. The same Include / Exclude / size / recursive rules apply.

### File Encoding

Default is `Auto`. If you know the file encoding, you can set it manually.

### Max file size (MB)

Limits the maximum file size to search.

## 5. Installing `rg`

If the app cannot find `rg`, it can prompt you to install it on Windows.

The install flow:

- uses `winget`
- shows a live install log window
- treats "already installed / no upgrade available" as usable

You can also trigger the install flow manually from the `安裝 rg` button or the `Settings` menu.

## 6. Settings and Diagnostics

The main window now uses a VS Code-style layout:

- left sidebar: `搜尋` and `設定` tabs
- upper-right panel: matched file list
- lower-right panel: preview and hit navigation

Use the left `設定` tab when you want to adjust search behavior or inspect the current engine state.

![Settings menu](assets/settings-menu.png)

### Menu support

- `設定`: jumps to the left settings tab
- `診斷資訊`: opens the same tab and refreshes engine, executable path, version, settings path, and folder count
- `安裝 ripgrep (rg)`: starts the Windows `winget` install flow manually

![Advanced Settings panel](assets/search-settings-dialog.png)

### Left `設定` tab fields

- `Recursive`: search subfolders
- `Case-sensitive`: match exact letter casing
- `Regular Expression`: treat the search text as regex
- `Also match file names`: list files whose name matches even when the content does not
- `File Encoding`: choose `Auto` or a specific encoding such as `utf-8` or `cp950`
- `Max file size (MB)`: skip files that are too large
- `Display lines`: controls how many context lines are shown in preview
- `Font size`: adjusts the table and preview font size

The settings tab stays inside the main window, so you can adjust options without losing the current results view. Settings are still saved automatically during normal app workflow.

## 7. Search Results

### Upper-right file list

- shows matched files
- supports filters by file name, root, extension, and hit count
- supports sorting

### Lower-right preview panel

- shows matching lines with context
- supports next / previous hit navigation
- can open the current file directly

## 8. Settings File

The app stores settings automatically.

Default Windows location:

```text
%APPDATA%\rg-search-gui\settings.json
```

If settings become corrupted, deleting that file is the simplest reset.

## 9. Common Issues

### Python launcher not found

If `run_rg_search_gui.bat` says it cannot find Python, your system does not expose `py` or `python`.

Check:

1. Python 3.10+ is installed
2. `py` or `python` works in a terminal
3. You reopened the terminal or app after installation

### `rg` not found

This usually means `ripgrep` is not installed yet.

You can:

- install it from the GUI prompt
- install it manually with `winget`

### Search is slow

Common causes:

- searching folders that are too large
- missing exclude patterns
- no file-size limit
- running without `rg`

Start by reducing folder scope, adding excludes, and lowering max file size.

### Search stops with a warning about 200,000 hits

The search is capped at 200,000 hits to keep memory and time bounded. Narrow the folders, the include pattern, or the keyword.

### Regex returns no result

Check:

- `Regular Expression` is enabled
- the pattern itself is valid
- include / exclude rules are not filtering the target files out

## 10. Terminal UI

The terminal version (`rg-log`, `rg-code`, `rg-search-tui`) is described in the [README](../README.md#terminal-ui-tui) and, in Traditional Chinese, in [docs/zh-TW/README.md](zh-TW/README.md). See also the [stress test report](zh-TW/stress-test.md) and the [no-install Windows build](zh-TW/portable-windows.md).
