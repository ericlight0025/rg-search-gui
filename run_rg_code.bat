@echo off
REM 啟動 rg-code（TUI，code 模式）。用法：run_rg_code.bat [資料夾 ...] [-q 關鍵字] [-g *.log]
setlocal
cd /d "%~dp0"

where py >nul 2>nul
if %errorlevel%==0 (
    py -c "import textual" >nul 2>nul || py -m pip install "textual>=0.80"
    py -c "import sys; from rg_search_gui.tui_main import main_code; sys.exit(main_code(sys.argv[1:]))" %*
    exit /b %errorlevel%
)

where python >nul 2>nul
if %errorlevel%==0 (
    python -c "import textual" >nul 2>nul || python -m pip install "textual>=0.80"
    python -c "import sys; from rg_search_gui.tui_main import main_code; sys.exit(main_code(sys.argv[1:]))" %*
    exit /b %errorlevel%
)

echo [ERROR] 找不到 Python 啟動器。
echo 請先安裝 Python 3.10+，並確認 py 或 python 已加入 PATH。
pause
endlocal
