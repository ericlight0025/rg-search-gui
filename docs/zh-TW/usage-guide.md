# 操作手冊

這份手冊是給第一次使用 `RG Search GUI` 的使用者。
重點不是講架構，而是讓你可以快速啟動、搜尋、排錯。

## 1. 使用前準備

- Windows
- Python 3.10 以上
- 建議安裝 `ripgrep (rg)` 以獲得較好的搜尋速度

## 2. 啟動方式

### 方式 1：Windows 啟動器

直接執行：

```text
run_rg_search_gui.bat
```

這個啟動器會先找 `py`，再找 `python`，不會綁死本機的絕對路徑。

### 方式 2：直接以模組啟動

```bash
python -m rg_search_gui
```

### 方式 3：安裝後啟動

```bash
pip install -e .
rg-search-gui
```

## 3. 第一次搜尋

建議第一次先做最小驗證：

1. 啟動程式
2. 先停在左側 `搜尋` 頁籤，加入一個小型資料夾
3. 在搜尋文字欄位輸入一個明確關鍵字
4. 按 `開始搜尋`
5. 確認右上有檔案列表，右下可看到命中內容預覽

## 4. 主要欄位說明

### 搜尋文字

要搜尋的關鍵字或樣式。這是必要欄位，不能為空。

### 根目錄

要搜尋的資料夾清單。可以加入多個資料夾。

### Include Files

用來限制搜尋哪些檔案，例如：

```text
*.py;*.md
```

### Exclude Files

用來排除資料夾或檔案，例如：

```text
.git;node_modules;__pycache__
```

### Recursive

勾選後會遞迴搜尋子資料夾。

### Case-sensitive

勾選後會區分大小寫。

### Regular Expression

勾選後會把 `Containing Text` 視為 regex。

### 也比對檔名

預設關閉。勾選後，**檔名**含搜尋文字的檔案，即使內容沒有命中也會列出。這類檔案在命中數欄顯示「檔名」、不受「最少命中」限制，預覽顯示檔案開頭。範圍照 Include／Exclude／大小／遞迴的設定。

### File Encoding

預設是 `Auto`。如果你知道目標檔案編碼，可以手動指定，例如 `utf-8` 或 `cp950`。

### Max file size (MB)

限制單一檔案最大搜尋大小。對大型資料夾很有用。

## 5. `rg` 安裝流程

如果程式啟動搜尋時找不到 `rg`，會跳出視窗問你要不要安裝。

安裝流程重點：

- 會優先使用 `winget`
- 會顯示安裝日誌視窗
- 若已安裝但沒有可升級版本，也會視為可用

你也可以手動按左側的 `安裝 rg` 按鈕，或從上方 `設定` 選單安裝。

## 6. 設定與診斷

主畫面現在是接近 VS Code 的工作區佈局：

- 左側側欄：`搜尋` / `設定` 頁籤
- 右上：檔案列表
- 右下：內容預覽與命中切換

當你要調整搜尋行為，或確認目前偵測到的搜尋引擎狀態時，主要使用左側的 `設定` 頁籤。

![Settings menu](../assets/settings-menu.png)

### 選單項目

- `開啟設定頁籤`：切到左側 `設定` 頁籤
- `診斷資訊`：切到同一頁籤，並刷新目前偵測到的引擎、執行檔路徑、版本、設定檔位置與資料夾數量
- `安裝 ripgrep (rg)`：手動觸發 Windows `winget` 安裝流程

![Advanced Settings panel](../assets/search-settings-dialog.png)

### 左側 `設定` 頁籤欄位

- `Recursive`：是否遞迴搜尋子資料夾
- `Case-sensitive`：是否區分大小寫
- `Regular Expression`：是否把搜尋文字視為 regex
- `也比對檔名`：檔名符合也列出，即使內容沒有命中
- `只查檔名（不查內容）`（終端機版）：不讀內容，只列出檔名符合的檔案；與「也比對檔名」擇一
- `File Encoding`：使用 `Auto` 或指定編碼，例如 `utf-8`、`cp950`
- `Max file size (MB)`：略過過大的檔案
- `Display lines`：控制預覽時顯示的上下文行數
- `Font size`：調整表格與預覽區字體大小

設定頁籤會留在主畫面裡，因此你可以一邊調整，一邊保留目前結果畫面；程式仍會在正常流程中自動保存設定。

## 7. 搜尋結果畫面

### 右上檔案列表

- 顯示有命中的檔案
- 可依檔名、root、副檔名、命中數量過濾
- 可排序

### 右下預覽區

- 顯示命中的內容與上下文
- 支援前後命中切換
- 可直接開啟目前檔案

## 8. 設定檔位置

程式會自動保存設定。

Windows 預設位置：

```text
%APPDATA%\rg-search-gui\settings.json
```

如果設定壞掉，最直接的處理方式是先刪除這個檔案，再重新啟動程式。

## 9. 常見問題

### 找不到 Python 啟動器

如果 `run_rg_search_gui.bat` 顯示找不到 Python，代表系統找不到 `py` 或 `python`。

處理方式：

1. 確認已安裝 Python 3.10+
2. 確認 `py` 或 `python` 可在終端機直接執行
3. 重新開新終端機或新視窗後再試一次

### 找不到 `rg`

這不一定是錯誤，只是目前機器沒安裝 `ripgrep`。

處理方式：

- 直接在 GUI 內按提示安裝
- 或手動用 `winget` 安裝

### 搜尋很慢

常見原因：

- 搜尋資料夾太大
- 未設定 exclude pattern
- 未限制檔案大小
- 沒有使用 `rg`

最小改善方式：

- 加入 `exclude` 規則
- 降低 `Max file size`
- 先縮小 `Folders` 範圍

### 搜尋停下來並提示命中超過 20 萬筆

為了控制記憶體與時間，一次搜尋最多收 20 萬筆命中。請縮小資料夾、Include 檔案類型或關鍵字。

### regex 沒結果

先確認：

- `Regular Expression` 是否有勾選
- regex 本身是否有效
- 是否被 `Include/Exclude` 規則過濾掉

## 10. 終端機版（TUI）

終端機版有 `rg-log`（查 log）、`rg-code`（查 Java／SQL）、`rg-search-tui`（全部情境）三個指令，用法見 [README](README.md#方式-4終端機版tui)。

- **查 Code** 預設搜 `*.js;*.jsp;*.java;*.xml;*.sql` 並比對檔名；可勾「整字比對」。命中 mapper `.xml` 時，預覽直接顯示整個 `<select id=…>` 區塊，標題顯示 `namespace.id`。
- 不能安裝軟體的跳板機：用[免安裝 Windows 版](portable-windows.md)（內含 Python 與 rg.exe）。
- 速度與驗收數據：[壓力測試報告](stress-test.md)（5 萬支程式約 1 秒內）。
