"""開檔與找執行檔的安全工具（GUI 與 TUI 共用，不依賴 tkinter／textual）。

重點：
- 不用 shutil.which：Windows 上它會先找「目前資料夾」，搜尋的資料夾裡若被放了 rg.bat、code.bat 會被執行。
- 不經過 .bat／.cmd 傳檔名：cmd.exe 會把檔名裡的 & ^ % 當指令解析（例如 a&calc.java）。
- 不把檔案交給 Windows 檔案關聯：.js 預設由 Windows Script Host 執行，.bat／.lnk／.url 也會直接執行。
"""

from __future__ import annotations

import os
import subprocess
from collections.abc import Iterable
from pathlib import Path

TEXT_EDITOR_SUFFIXES = {
    ".cfg", ".conf", ".csv", ".env", ".ini", ".java", ".js", ".json", ".jsp", ".jsx", ".log", ".md",
    ".properties", ".pyi", ".sql", ".text", ".toml", ".ts", ".tsx", ".txt", ".xml", ".yaml", ".yml",
}
DANGEROUS_OPEN_SUFFIXES = {
    ".appref-ms", ".application", ".bat", ".cab", ".chm", ".cmd", ".com", ".command", ".cpl", ".desktop",
    ".diagcab", ".exe", ".gadget", ".hta", ".ins", ".isp", ".jar", ".jse", ".library-ms", ".lnk", ".mht",
    ".mhtml", ".msc", ".msh", ".msi", ".msp", ".pif", ".ps1", ".ps1xml", ".ps2", ".ps2xml", ".psc1", ".psc2",
    ".py", ".pyw", ".reg", ".scf", ".scr", ".sct", ".search-ms", ".settingcontent-ms", ".sh", ".shb",
    ".url", ".vb", ".vbe", ".vbs", ".ws", ".wsc", ".wsf", ".wsh",
}


def _is_windows() -> bool:
    return os.name == "nt"


def which_outside_cwd(name: str, extensions: Iterable[str] | None = None) -> str | None:
    """在 PATH 裡找執行檔，但跳過目前資料夾與相對路徑。

    extensions：Windows 要嘗試的副檔名（預設只找 .exe，避免找到會經 cmd.exe 解析參數的 .bat／.cmd）。
    """
    if _is_windows():
        exts = [""] if os.path.splitext(name)[1] else list(extensions or (".exe",))
    else:
        exts = [""]
    for directory in os.environ.get("PATH", "").split(os.pathsep):
        directory = directory.strip().strip('"')
        if not directory or not os.path.isabs(directory):
            continue
        for ext in exts:
            candidate = os.path.join(directory, name + ext)
            if os.path.isfile(candidate) and os.access(candidate, os.X_OK):
                return candidate
    return None


def system_exe(name: str) -> str:
    """Windows 內建程式（notepad.exe、explorer.exe）用絕對路徑，不靠 PATH 與目前資料夾。"""
    root = os.environ.get("SystemRoot") or os.environ.get("windir") or r"C:\Windows"
    for candidate in (Path(root) / "System32" / name, Path(root) / name):
        if candidate.is_file():
            return str(candidate)
    return name


def find_vscode() -> str | None:
    """回傳 VS Code 主程式。Windows 回傳 Code.exe，不回傳 bin\\code.cmd（.cmd 參數會被 cmd.exe 解析）。"""
    if not _is_windows():
        return which_outside_cwd("code")
    candidates: list[Path] = []
    code_cmd = which_outside_cwd("code", extensions=(".cmd",))
    if code_cmd:
        # 安裝目錄\bin\code.cmd → 安裝目錄\Code.exe
        candidates.append(Path(code_cmd).resolve().parent.parent / "Code.exe")
    for env_name, sub_dir in (
        ("LOCALAPPDATA", r"Programs\Microsoft VS Code"),
        ("ProgramFiles", "Microsoft VS Code"),
        ("ProgramFiles(x86)", "Microsoft VS Code"),
    ):
        base = os.environ.get(env_name)
        if base:
            candidates.append(Path(base) / sub_dir / "Code.exe")
    for candidate in candidates:
        if candidate.is_file():
            return str(candidate)
    return None


def open_in_vscode(code_exe: str, file_path: Path, line: int) -> None:
    """用 VS Code 開到指定行。路徑一律轉成絕對路徑，不會以 - 開頭被當成參數。"""
    target = Path(file_path).absolute()
    subprocess.Popen(
        [code_exe, "-g", f"{target}:{max(1, int(line))}"],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


def open_path_safely(file_path: Path, confirm=None) -> str | None:
    """不經 VS Code 時的開檔規則。

    回傳 "reveal"（可執行類型，只在檔案總管中選取）、"open_text"（用文字編輯器開）、
    "open"（使用者確認後交給關聯程式）、"cancelled"（未確認或無法安全開啟）、None（失敗）。
    """
    suffix = file_path.suffix.lower()
    try:
        if _is_windows():
            if suffix in DANGEROUS_OPEN_SUFFIXES:
                subprocess.Popen([system_exe("explorer.exe"), f"/select,{file_path}"])
                return "reveal"
            if suffix in TEXT_EDITOR_SUFFIXES:
                subprocess.Popen([system_exe("notepad.exe"), str(file_path)])
                return "open_text"
            # 其他類型（巨集文件…）黑名單列不完，交給關聯程式前一律先確認。
            if confirm is None or not confirm(file_path):
                return "cancelled"
            os.startfile(str(file_path))  # type: ignore[attr-defined]
            return "open"
        if suffix in DANGEROUS_OPEN_SUFFIXES or suffix not in TEXT_EDITOR_SUFFIXES:
            return "cancelled"
        opener = which_outside_cwd("open") or which_outside_cwd("xdg-open")
        if not opener:
            return None
        subprocess.Popen([opener, str(Path(file_path).absolute())])
        return "open_text"
    except Exception:
        return None
