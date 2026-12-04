# 免安裝 Windows 版（跳板機用）

給不能安裝軟體、不能上網的機器：整個資料夾複製過去就能用，**不需要 Python、不需要安裝、不需要網路**。

## 內容

| 項目 | 說明 |
|---|---|
| `rg-code.bat` | 查 Java／SQL／JSP／JS 原始碼（青色 bar） |
| `rg-log.bat` | 查 log（綠色 bar） |
| `rg-search-tui.bat` | 全部情境 |
| `python\` | 內嵌 Python 3.12 |
| `site\` | textual 等套件 |
| `app\` | 本工具程式，內含 `rg.exe`（ripgrep 14.1.1） |
| `LICENSE.txt`、`THIRD_PARTY_NOTICES.txt`、`licenses\` | 授權（本工具 MIT，第三方各自授權） |

大小約 49 MB（zip 約 17 MB）。只含終端機版（TUI），不含 Tkinter 圖形介面。

## 使用

1. 解壓縮（或直接複製資料夾）到目標機器，路徑建議不含中文與空白，例如 `D:\tools\rg-search-portable`。
2. 開啟 **Windows Terminal**（顏色與滑鼠點擊效果最好；舊的 cmd 也能用但顏色較差）。
3. 執行：

```bat
rg-code.bat D:\src -q POLICY_MAIN
rg-code.bat D:\src\a D:\src\b -q user_id -p code
rg-log.bat D:\logs -q timeout
```

參數：資料夾（可多個）、`-q` 關鍵字、`-g` 包含檔案、`-x` 排除檔案、`-p` 情境（`code`／`sql`／`java`／`log`）、`-e` 編碼（預設自動偵測 UTF-8／Big5）。不給參數就直接開啟，在畫面上輸入。

操作與快捷鍵見 [使用說明](usage-guide.md) 與 [README](README.md#方式-4終端機版tui)。常用：`Enter` 搜尋、`n`／`N` 下一筆／上一筆、`F4` 收合設定、`F6` 換版型、點檔名開檔。

## 查 Code 情境

預設搜 `*.js;*.jsp;*.java;*.xml;*.sql`，同時比對檔名；可勾「整字比對」（搜 `USER_ID` 不會命中 `USER_ID_OLD`）。命中 mapper `.xml` 時，預覽會顯示整個 `<select id=…>` 區塊，標題顯示 `namespace.id`。

## 常見問題

- **公司擋 .bat 或 python.exe**：這是資安政策，需請資安加白名單；或改在能執行的機器上用。
- **畫面亂碼／沒有顏色**：改用 Windows Terminal。
- **點檔名沒開 VS Code**：沒有安裝 VS Code 時會用系統預設程式開檔。
- **中文檔案亂碼**：用 `-e big5` 指定編碼。
- **搜很慢**：確認用的是 `rg-code.bat`（內建 rg）。數字見 [壓力測試報告](stress-test.md)：5 萬支程式約 1 秒內。

## 自己重新打包

在任何有網路的機器上：

```bash
pip install textual
python tools/build_portable.py dist/rg-search-portable
```

腳本會下載 Python（NuGet）、textual 的 Windows 輪檔、ripgrep，組成資料夾。Linux 也能執行。**組好後請先在一台 Windows 試跑一次再帶進去**。
