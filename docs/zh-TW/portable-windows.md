# 免安裝 Windows 版（跳板機用）

給不能安裝軟體、不能上網的機器：整個資料夾複製過去就能用，**不需要 Python、不需要安裝、不需要網路**。

## 內容

| 項目 | 說明 |
|---|---|
| `rg-code.bat` | 查 Java／SQL／JSP／JS 原始碼（青色 bar） |
| `rg-log.bat` | 查 log（綠色 bar） |
| `rg-search-tui.bat` | 全部情境 |
| `python\` | 內嵌 Python 3.14（已移除用不到的 ssl／sqlite／tkinter） |
| `site\` | textual 等套件 |
| `app\` | 本工具程式與入口 `rg_launch.py`，內含 `rg.exe`（ripgrep 14.1.1） |
| `LICENSE.txt`、`THIRD_PARTY_NOTICES.txt`、`licenses\` | 授權（本工具 MIT，第三方各自授權） |

大小約 43 MB。只含終端機版（TUI），不含 Tkinter 圖形介面。

## 使用

1. 解壓縮（或直接複製資料夾）到目標機器，路徑建議不含中文與空白。**請放在只有自己能寫入的位置**（例如 `%USERPROFILE%\tools\rg-search-portable`），不要放在共用可寫的資料夾，否則別人可以替換裡面的程式或 DLL。
2. 開啟 **Windows Terminal**（顏色與滑鼠點擊效果最好；舊的 cmd 也能用但顏色較差）。
3. 執行：

```bat
rg-code.bat D:\src -q POLICY_MAIN
rg-code.bat D:\src\a D:\src\b -q user_id -p code
rg-log.bat D:\logs -q timeout
```

參數：資料夾（可多個）、`-q` 關鍵字、`-n` 只查檔名（不讀內容）、`-g` 包含檔案、`-x` 排除檔案、`-p` 情境（`code`／`sql`／`java`／`log`）、`-e` 編碼（預設自動偵測 UTF-8／Big5）。不給參數就直接開啟，在畫面上輸入。

操作與快捷鍵見 [使用說明](usage-guide.md) 與 [README](README.md#方式-4終端機版tui)。常用：`Enter` 搜尋、`n`／`N` 下一筆／上一筆、`F4` 收合設定、`F6` 換版型、點檔名開檔。

## 查 Code 情境

預設搜 `*.js;*.jsp;*.java;*.xml;*.sql`，同時比對檔名；可勾「整字比對」（搜 `USER_ID` 不會命中 `USER_ID_OLD`）。只想找檔案（例如 `PolicyMapper.xml`）就勾「只查檔名（不查內容）」或加 `-n`：例如 `rg-code.bat D:\src -q policymapper -n`。命中 mapper `.xml` 時，預覽會顯示整個 `<select id=…>` 區塊，標題顯示 `namespace.id`。

## 常見問題

- **公司擋 .bat 或 python.exe**：這是資安政策，需請資安加白名單；或改在能執行的機器上用。
- **畫面亂碼／沒有顏色**：改用 Windows Terminal。
- **點檔名沒開 VS Code**：沒有安裝 VS Code 時，文字檔（.java、.js、.jsp、.xml、.sql、.log 等）改用記事本開；.bat、.exe 等可執行檔只在檔案總管中選取，其他類型不直接開（避免 Windows 檔案關聯把 .js 之類的檔案直接執行），可按 Enter 完整檢視。
- **中文檔案亂碼**：用 `-e big5` 指定編碼。
- **搜很慢**：確認用的是 `rg-code.bat`（內建 rg）。數字見 [壓力測試報告](stress-test.md)：5 萬支程式約 1 秒內。

## 自己重新打包

在任何有網路的機器上：

```bash
python tools/build_portable.py dist/rg-search-portable
```

腳本會下載 Python（NuGet）、textual 的 Windows 輪檔、ripgrep，組成資料夾。版本與 SHA256 都鎖在 `tools/build_portable.py` 與 `tools/portable-requirements.txt`，下載內容不符就中止。Linux 也能執行。**組好後請先在一台 Windows 試跑一次再帶進去**。

## 安全設計

- `.bat` 用 `python.exe -I` 執行 `app\rg_launch.py`：不把目前資料夾放進模組搜尋路徑，在任何資料夾執行都不會載入那裡的 `.py`；也不讀 `PYTHONPATH` 等環境變數與使用者 site-packages。
- 開檔：VS Code 直接呼叫 `Code.exe`，不經 `code.cmd`（cmd.exe 會把檔名裡的 `&` 當指令）；找程式時不找目前資料夾。
- 預覽會把檔案內容與檔名裡的終端機控制字元（ESC 等）換成 `�`，log 裡夾帶的控制序列不能改剪貼簿或偽造畫面。
- rg 加 `--no-config`，不讀 `RIPGREP_CONFIG_PATH`。
