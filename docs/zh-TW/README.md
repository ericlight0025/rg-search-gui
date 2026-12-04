# RG Search GUI

這是一個以 Python 與 Tkinter 製作的桌面全文搜尋工具，主要目標是讓你不用一直切回終端機，也能快速跨多個資料夾搜尋文字內容。
維護者：`Javalight`
這是一個獨立開發的 GUI 工具，與 `ripgrep` 專案無官方隸屬、合作或背書關係。

English README: [../../README.md](../../README.md)

## 這個專案在做什麼

- 支援多資料夾搜尋
- 支援 include / exclude pattern
- 支援大小寫敏感與 regex
- 可勾選「也比對檔名」：檔名含關鍵字的檔案，即使內容沒命中也列出
- 終端機版可勾選「只查檔名（不查內容）」：不讀檔案內容，只列出檔名符合的檔案（與「也比對檔名」擇一）
- 支援搜尋中即時串流顯示結果
- 支援命中內容預覽與簡單語法高亮
- 主畫面採用接近 VS Code 的左右工作區配置
- Windows 下若缺少 `rg`，可在 GUI 內提示安裝並顯示安裝日誌

## 執行方式

### 方式 1：安裝後啟動

```bash
pip install -e .
rg-search-gui
```

### 方式 2：直接以模組啟動

```bash
python -m rg_search_gui
```

### 方式 3：Windows 啟動器

直接執行 `run_rg_search_gui.bat`
這個啟動器不會綁死本機 `C:\...` Python 路徑，會先嘗試 `py`，再嘗試 `PATH` 內的 `python`

### 方式 4：終端機版（TUI）

終端機版分成兩個指令，共用同一套搜尋核心，標題列顏色不同，一眼分得出來：

| 指令 | 用途 | 配色 | 預設 |
|---|---|---|---|
| `rg-log` | 查 log | 綠 | `*.log`、ERROR/WARN 層級篩選、依修改時間排序、標準版型 |
| `rg-code` | 查 Java／SQL | 青藍 | 查 Code（`*.js;*.jsp;*.java;*.xml;*.sql`）、也比對檔名、整字比對、命中 mapper xml 時顯示整段 `<select id>` 與 `namespace.id`、預覽在上 |

畫面：搜尋框在右上最上面，左邊只放設定（`F4` 收合）；`F6` 切換五種版型（預覽在上、標準、左右、專注預覽、清單為主）；滑鼠點檔名可直接開檔。一次搜尋最多收 20 萬筆命中，超過會停下並提示縮小條件。

兩個指令各自記住自己的設定（`~/.rg_search_tui/settings-log.json`、`settings-code.json`）。Windows 可直接執行 `run_rg_log.bat`、`run_rg_code.bat`。原本的 `rg-search-tui` 保留，包含全部情境。

![rg-log](../assets/tui-rg-log.png)

### 效能

在 4 核心機器、用 `rg` 引擎，對 1,000～50,000 支模擬程式（java、jsp、mapper xml、sql，一成 java 為 cp950）實測：少見關鍵字 1,000 支 0.01 秒、50,000 支 0.23 秒；中文關鍵字 0.02／0.37 秒；「也比對檔名」在 50,000 支多 0.44 秒。沒有 `rg` 時的 Python 備援，50,000 支約 4 秒。可用 `tools/stress_gen.py`、`tools/stress_bench.py` 重現。完整數據與方法見 [壓力測試報告](stress-test.md)；跳板機等無法安裝軟體的環境見 [免安裝 Windows 版](portable-windows.md)。
![rg-code](../assets/tui-rg-code.png)

不想開視窗、或要在遠端主機上查 log，可以用終端機版。搜尋核心跟 GUI 共用，版面是左邊搜尋條件、右上檔案清單、右下命中預覽，全程鍵盤操作，適合幾十萬到幾百萬行的 log。

![TUI 畫面](../assets/tui-preview.png)

精簡版面：搜尋框固定在右上最上面，旁邊一行顯示目前情境與範圍。左邊只放設定：情境（查 log、查 Code、查 SQL、查 Java、自訂）、資料夾、包含／排除、勾選項目，按 `F4`（或 `Ctrl+B`）收合，每次搜尋後自動收起；下次開啟沿用上次設定（存在 `~/.rg_search_tui/settings.json`），已設定過就直接收起。也可以用 `-p code`（或 `sql`／`java`／`log`）直接指定情境。勾「整字比對」搜 `USER_ID` 不會命中 `USER_ID_OLD`。勾「只查檔名（不查內容）」（或 `-n`）只列出檔名符合的檔案，不讀內容，適合找 `PolicyMapper.xml` 這類檔案；大小寫、整字、Regex 設定照樣套用在檔名上，命中數欄顯示「檔名」，預覽顯示檔案開頭。ERROR/WARN 層級篩選只在「查 log」顯示。

![精簡後的 TUI](../assets/tui-simplified.png)

```bash
pip install -e .[tui]
rg-search-tui D:\logs -q timeout -g "*.log"
```

Windows 也可以直接執行 `run_rg_search_tui.bat D:\logs -q timeout`（第一次會自動安裝 `textual`）。

| 按鍵 | 功能 |
|---|---|
| `Enter`（搜尋框） | 開始搜尋；`↑` / `↓` 叫回最近 20 次搜尋 |
| `n` / `N` | 下一筆 / 上一筆命中（會跨檔案） |
| `]` / `[` | 下一個 / 上一個檔案 |
| `1` / `2` / `0` | 只看 ERROR / ERROR+WARN / 全部 |
| `f` | 在結果裡再篩：空白分隔多個字，`-字` 表示排除 |
| `+` / `-` | 前後文 0、2、5、10、20 行 |
| 滑鼠點檔名 | 直接開啟檔案：有 VS Code 就開到第一筆命中那一行；沒有就用記事本開文字檔，可執行檔只在檔案總管中選取 |
| `Enter`（檔案清單） | 完整檢視：以命中行為中心看原檔，Esc 返回 |
| `s` | 檔案排序：命中數、檔名、修改時間 |
| `o` / `y` / `e` | 用 VS Code 開到那一行 / 複製命中與前後文 / 匯出篩選後結果成 `.log` |
| `Esc` | 停止搜尋 |
| `F4` | 打開 / 收起左邊設定 |
| `F6` | 切換版型：預覽在上（預設）、標準、左右、專注預覽、清單為主（會記住） |
| `Ctrl+B` / `?` | 收起側欄 / 顯示所有快捷鍵 |

沒有 `rg` 時會改用 Python 搜尋（大量 log 會很慢）。編碼預設 `Auto`，預覽會自動判斷 Big5（cp950），中文關鍵字也會再用 Big5 搜一次。

## 需求

- Python 3.10 以上
- Windows 為主要目標環境
- 建議安裝 `ripgrep (rg)` 以獲得最佳搜尋效能

## 專案定位

這個專案目前適合作為公開 MVP：

- 原始碼清楚
- 功能聚焦在搜尋主線
- 可直接本機執行
- 沒有過度框架化

如果之後要擴大受眾，可以再補 GitHub Releases 的 `.exe` 版本。

## 補充文件

- 英文首頁文件：[../../README.md](../../README.md)
- 英文操作手冊：[../user-guide.md](../user-guide.md)
- 操作手冊：[usage-guide.md](usage-guide.md)
- 歷史整理文件 / 原始碼參考：[rg-search-gui-spec.md](rg-search-gui-spec.md)
- 版本記錄：[../../CHANGELOG.md](../../CHANGELOG.md)

## 授權

本專案採用 MIT License。
白話來說，別人可以使用、修改、散布這個專案，但必須保留原本的授權聲明。

## 貢獻

如果你要提 issue 或 PR，請先看 [../../CONTRIBUTING.md](../../CONTRIBUTING.md)。
