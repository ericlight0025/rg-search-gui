"""免安裝版入口（build_portable.py 會複製到 app/rg_launch.py）。

.bat 用 `python.exe -I` 執行本檔：
- 不把目前資料夾放進 sys.path（`python -c` 會放），在別人可寫的資料夾執行也不會載入那裡的 json.py、textual/ 等；
- 不讀 PYTHONPATH／PYTHONHOME 等環境變數，也不載入使用者 site-packages 的 .pth。
所需路徑（app、site）由本檔自己加入。
"""

import os
import sys

ENTRIES = {"main", "main_code", "main_log"}


def _run() -> int:
    here = os.path.dirname(os.path.abspath(__file__))
    sys.path[:0] = [here, os.path.join(os.path.dirname(here), "site")]
    if len(sys.argv) < 2 or sys.argv[1] not in ENTRIES:
        print("用法：rg_launch.py {main|main_code|main_log} [參數...]", file=sys.stderr)
        return 2
    from rg_search_gui import tui_main

    return getattr(tui_main, sys.argv[1])(sys.argv[2:])


if __name__ == "__main__":
    sys.exit(_run())
