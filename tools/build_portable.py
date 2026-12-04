"""組出免安裝的 Windows 版資料夾（不用裝 Python、不用上網，整個資料夾複製過去就能跑）。

在任何有網路的機器上執行（Linux / Windows 都可以）：

    python tools/build_portable.py [輸出資料夾，預設 dist/rg-search-portable]

組出來的內容：
  python/        完整 Python 3.14（NuGet 的 python 套件，解壓即用；已移除用不到的 ssl／sqlite／tkinter）
  site/          textual 及其相依套件（win_amd64 輪檔，已解壓）
  app/           本專案的 rg_search_gui 原始碼（內含 resources/rg.exe）與 rg_launch.py 入口
  rg-code.bat / rg-log.bat / rg-search-tui.bat   雙擊或在 cmd 執行的入口
"""
from __future__ import annotations

import hashlib
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import zipfile
from pathlib import Path

# 版本與 SHA256 都鎖死；升級時一起改。下載內容不符就中止，不會把被換掉的檔案包進去。
# Python：NuGet 的 python 套件（PSF 發行），SHA256 由 NuGet catalog 的 SHA512 核對過。
PY_VERSION = "3.14.10"
PY_SHA256 = "f54ba67c9951c3d773ea47d2bb095150c037c399f0423a968bcda22809241784"
# ripgrep：與 GitHub release 附的 .sha256 相同。
RG_VERSION = "14.1.1"
RG_SHA256 = "d0f534024c42afd6cb4d38907c25cd2b249b79bbe6cc1dbee8e3e37c2b6e25a1"
REQUIREMENTS = Path(__file__).resolve().parent / "portable-requirements.txt"
PY_URL = f"https://api.nuget.org/v3-flatcontainer/python/{PY_VERSION}/python.{PY_VERSION}.nupkg"
RG_URL = (
    f"https://github.com/BurntSushi/ripgrep/releases/download/{RG_VERSION}/"
    f"ripgrep-{RG_VERSION}-x86_64-pc-windows-msvc.zip"
)
ROOT = Path(__file__).resolve().parent.parent

# -I：不把目前資料夾放進 sys.path、不讀 PYTHON* 環境變數與使用者 site-packages（見 tools/portable_launch.py）。
# -B 取代 PYTHONDONTWRITEBYTECODE，-X utf8 取代 PYTHONUTF8（-I 會忽略這兩個環境變數）。
BAT = """@echo off
REM {name}：免安裝版，不需要 Python。用法：{name}.bat [資料夾 ...] [-q 關鍵字] [-g *.log]
setlocal
set "HERE=%~dp0"
"%HERE%python\\python.exe" -I -B -X utf8 "%HERE%app\\rg_launch.py" {func} %*
if errorlevel 1 pause
endlocal
"""
ENTRIES = {"rg-code": "main_code", "rg-log": "main_log", "rg-search-tui": "main"}


def download(url: str, dest: Path, sha256: str) -> None:
    print(f"下載 {url}")
    with urllib.request.urlopen(url, timeout=120) as resp, dest.open("wb") as fh:
        shutil.copyfileobj(resp, fh)
    actual = hashlib.sha256(dest.read_bytes()).hexdigest()
    if actual != sha256:
        raise SystemExit(f"SHA256 不符，停止打包：{url}\n  預期 {sha256}\n  實際 {actual}")


def main() -> int:
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "dist" / "rg-search-portable"
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    with tempfile.TemporaryDirectory() as tmp_name:
        tmp = Path(tmp_name)

        # 1. Python
        nupkg = tmp / "python.nupkg"
        download(PY_URL, nupkg, PY_SHA256)
        with zipfile.ZipFile(nupkg) as zf:
            members = [m for m in zf.namelist() if m.startswith("tools/")]
            for m in members:
                target = out / "python" / m[len("tools/"):]
                if m.endswith("/"):
                    target.mkdir(parents=True, exist_ok=True)
                else:
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(zf.read(m))
        # 用不到的部分：說明文件、測試、tkinter、pip、venv。
        # 本工具不連網、不用資料庫，ssl／hashlib（OpenSSL）與 sqlite 一併移除，少帶會被弱掃掃到的元件。
        for junk in ("Doc", "Lib/test", "Lib/idlelib", "Lib/tkinter", "tcl", "Lib/site-packages",
                     "Lib/ensurepip", "Lib/venv", "Lib/sqlite3", "Lib/turtledemo", "Scripts"):
            shutil.rmtree(out / "python" / junk, ignore_errors=True)
        for pattern in ("_tkinter.pyd", "tcl*.dll", "tk*.dll", "_ssl.pyd", "_hashlib.pyd", "libssl-*.dll",
                        "libcrypto-*.dll", "_sqlite3.pyd", "sqlite3.dll"):
            for f in (out / "python").rglob(pattern):
                f.unlink()

        # 2. textual 與相依套件：版本與 SHA256 鎖在 portable-requirements.txt（--require-hashes）
        wheels = tmp / "wheels"
        subprocess.run(
            [sys.executable, "-m", "pip", "download", "--require-hashes", "--no-deps", "-r", str(REQUIREMENTS),
             "--platform", "win_amd64", "--python-version", PY_VERSION.rsplit(".", 1)[0],
             "--only-binary=:all:", "-d", str(wheels)],
            check=True,
        )
        site = out / "site"
        site.mkdir()
        for wheel in wheels.glob("*.whl"):
            with zipfile.ZipFile(wheel) as zf:
                zf.extractall(site)

        # 3. 原始碼 + rg.exe
        app = out / "app"
        shutil.copytree(ROOT / "rg_search_gui", app / "rg_search_gui",
                        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        rg_zip = tmp / "rg.zip"
        download(RG_URL, rg_zip, RG_SHA256)
        res = app / "rg_search_gui" / "resources"
        res.mkdir(exist_ok=True)
        with zipfile.ZipFile(rg_zip) as zf:
            exe = next(n for n in zf.namelist() if n.endswith("/rg.exe"))
            (res / "rg.exe").write_bytes(zf.read(exe))
            # ripgrep 授權（MIT / Unlicense）：再散布要附上。
            lic = out / "licenses" / "ripgrep"
            lic.mkdir(parents=True)
            for n in zf.namelist():
                if n.rsplit("/", 1)[-1] in ("LICENSE-MIT", "UNLICENSE", "COPYING"):
                    (lic / n.rsplit("/", 1)[-1]).write_bytes(zf.read(n))
    shutil.copy(ROOT / "LICENSE", out / "LICENSE.txt")

    # 4. 入口
    shutil.copy(Path(__file__).resolve().parent / "portable_launch.py", out / "app" / "rg_launch.py")
    for name, func in ENTRIES.items():
        (out / f"{name}.bat").write_bytes(BAT.format(name=name, func=func).replace("\n", "\r\n").encode("utf-8"))
    (out / "README.txt").write_text(
        "免安裝版：整個資料夾複製到目標機器，執行 rg-code.bat（查 Java/SQL）或 rg-log.bat（查 log）。\r\n"
        "不需要 Python、不需要上網。建議在 Windows Terminal 開啟，顏色與滑鼠點擊效果最好。\r\n"
        "安全：請放在只有自己能寫入的位置（例如 %USERPROFILE%\\tools），不要放在共用可寫的資料夾，\r\n"
        "否則別人可以替換裡面的程式或 DLL。\r\n"
        "範例：rg-code.bat D:\\src -q POLICY_MAIN\r\n",
        encoding="utf-8",
    )
    (out / "THIRD_PARTY_NOTICES.txt").write_text(
        "本資料夾內含第三方軟體，各自授權如下（皆允許再散布，需保留授權文字）：\r\n\r\n"
        f"- Python {PY_VERSION}（PSF License）：python\\LICENSE.txt\r\n"
        "- textual、rich、markdown-it-py、mdit-py-plugins、linkify-it-py、mdurl、platformdirs、"
        "typing-extensions、Pygments（MIT / BSD / PSF）：site\\*.dist-info\\ 內的授權檔\r\n"
        f"- ripgrep {RG_VERSION}（MIT / Unlicense）：licenses\\ripgrep\\\r\n"
        "- 本工具 rg-search-gui（MIT）：LICENSE.txt\r\n",
        encoding="utf-8",
    )
    size = sum(f.stat().st_size for f in out.rglob("*") if f.is_file()) / 1e6
    print(f"完成：{out}（{size:.0f} MB）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
