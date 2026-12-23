"""安全性回歸測試。"""

from __future__ import annotations

import os
import stat
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from rg_search_gui.models import SearchOptions
from rg_search_gui.search_service import _start_rg_process
from rg_search_gui import open_helpers
from rg_search_gui.open_helpers import find_vscode, open_in_vscode, open_path_safely, which_outside_cwd
from rg_search_gui.search_helpers import _find_match_spans, regex_may_backtrack, strip_control_chars


class SearchServiceSecurityTests(unittest.TestCase):
    def test_rg_query_starting_with_dash_is_passed_as_pattern(self) -> None:
        options = SearchOptions(
            folders=[Path(r"C:\repo")],
            include_patterns=["*.py"],
            exclude_patterns=[],
            text="--version",
            recursive=True,
            case_sensitive=False,
            use_regex=False,
            encoding="Auto",
            max_file_size_mb=5,
        )
        mock_process = Mock()

        with patch("rg_search_gui.search_service.subprocess.Popen", return_value=mock_process) as popen:
            _start_rg_process("rg", options, Path(r"C:\repo"))

        cmd = popen.call_args.args[0]
        self.assertIn("-e", cmd)
        self.assertIn("--", cmd)
        pattern_index = cmd.index("-e") + 1
        self.assertEqual(cmd[pattern_index], "--version")
        self.assertEqual(cmd[-2:], ["--", "."])

    def test_rg_ignores_ripgrep_config_file(self) -> None:
        options = SearchOptions(
            folders=[Path("/repo")], include_patterns=["*"], exclude_patterns=[], text="x", recursive=True,
            case_sensitive=False, use_regex=False, encoding="Auto", max_file_size_mb=5,
        )
        with patch("rg_search_gui.search_service.subprocess.Popen") as popen:
            _start_rg_process("rg", options, Path("/repo"))
        self.assertIn("--no-config", popen.call_args.args[0])



WIN = patch.object(open_helpers, "_is_windows", return_value=True)
SYSTEM_EXE = patch.object(open_helpers, "system_exe", side_effect=lambda name: name)


class OpenPathSecurityTests(unittest.TestCase):
    """沒有 VS Code 時的開檔規則（GUI 與 TUI 共用）。"""

    def setUp(self) -> None:
        WIN.start()
        SYSTEM_EXE.start()
        self.addCleanup(WIN.stop)
        self.addCleanup(SYSTEM_EXE.stop)
        startfile = patch.object(open_helpers.os, "startfile", create=True)
        popen = patch.object(open_helpers.subprocess, "Popen")
        self.startfile = startfile.start()
        self.popen = popen.start()
        self.addCleanup(startfile.stop)
        self.addCleanup(popen.stop)

    def test_batch_file_is_only_revealed_in_explorer(self) -> None:
        file_path = Path(r"C:\temp\deploy.bat")
        self.assertEqual(open_path_safely(file_path), "reveal")
        self.popen.assert_called_once_with(["explorer.exe", f"/select,{file_path}"])
        self.startfile.assert_not_called()

    def test_text_file_opens_in_notepad(self) -> None:
        file_path = Path(r"C:\temp\query.sql")
        self.assertEqual(open_path_safely(file_path), "open_text")
        self.popen.assert_called_once_with(["notepad.exe", str(file_path)])
        self.startfile.assert_not_called()

    def test_js_and_jsp_never_go_to_file_association(self) -> None:
        # Windows 預設用 Windows Script Host 執行 .js。
        for name in ("app.js", "index.jsp"):
            self.assertEqual(open_path_safely(Path("C:/src") / name), "open_text")
        self.startfile.assert_not_called()

    def test_other_types_need_confirmation(self) -> None:
        file_path = Path(r"C:\temp\report.xlsm")
        self.assertEqual(open_path_safely(file_path), "cancelled")
        self.assertEqual(open_path_safely(file_path, confirm=lambda _path: False), "cancelled")
        self.startfile.assert_not_called()
        self.assertEqual(open_path_safely(file_path, confirm=lambda _path: True), "open")
        self.startfile.assert_called_once_with(str(file_path))
        self.popen.assert_not_called()


class ExecutableLookupTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp()).resolve()  # Windows 的 TEMP 可能是 8.3 短檔名，先展開才比得起來
        self.old_cwd = os.getcwd()
        self.addCleanup(lambda: os.chdir(self.old_cwd))

    def _exe(self, path: Path) -> Path:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("x")
        path.chmod(path.stat().st_mode | stat.S_IEXEC)
        return path

    def test_current_directory_and_relative_path_entries_are_skipped(self) -> None:
        rg = "rg.exe" if os.name == "nt" else "rg"
        self._exe(self.tmp / "planted" / rg)
        os.chdir(self.tmp / "planted")
        with patch.dict(os.environ, {"PATH": os.pathsep.join(["", ".", "planted"])}):
            self.assertIsNone(which_outside_cwd("rg"))
        real = self._exe(self.tmp / "bin" / rg)
        with patch.dict(os.environ, {"PATH": os.pathsep.join([".", str(real.parent)])}):
            self.assertEqual(which_outside_cwd("rg"), str(real))

    def test_windows_lookup_ignores_batch_files_by_default(self) -> None:
        self._exe(self.tmp / "bin" / "rg.bat")
        with WIN, patch.dict(os.environ, {"PATH": str(self.tmp / "bin")}):
            self.assertIsNone(which_outside_cwd("rg"))
            exe = self._exe(self.tmp / "bin" / "rg.exe")
            self.assertEqual(which_outside_cwd("rg"), str(exe))

    def test_vscode_resolves_to_code_exe_not_code_cmd(self) -> None:
        install = self.tmp / "Microsoft VS Code"
        self._exe(install / "bin" / "code.cmd")
        with WIN, patch.dict(os.environ, {"PATH": str(install / "bin"), "LOCALAPPDATA": "", "ProgramFiles": ""}):
            self.assertIsNone(find_vscode())  # 只有 code.cmd、沒有 Code.exe：不用
            code_exe = self._exe(install / "Code.exe")
            self.assertEqual(find_vscode(), str(code_exe))

    def test_open_in_vscode_passes_absolute_path_as_one_argument(self) -> None:
        with patch.object(open_helpers.subprocess, "Popen") as popen:
            open_in_vscode("Code.exe", Path("a&calc.java"), 12)
        cmd = popen.call_args.args[0]
        self.assertEqual(cmd[:2], ["Code.exe", "-g"])
        self.assertEqual(len(cmd), 3)
        self.assertTrue(Path(cmd[2].rsplit(":", 1)[0]).is_absolute())
        self.assertTrue(cmd[2].endswith("a&calc.java:12"))


class DisplaySecurityTests(unittest.TestCase):
    def test_terminal_escape_sequences_are_neutralised(self) -> None:
        line = "user=\x1b]52;c;ZXZpbA==\x07 \x1b[2J\tok\x9b31m"
        cleaned = strip_control_chars(line)
        self.assertNotIn("\x1b", cleaned)
        self.assertNotIn("\x07", cleaned)
        self.assertNotIn("\x9b", cleaned)
        self.assertIn("\t", cleaned)
        self.assertEqual(len(cleaned), len(line))

    def test_backtracking_regex_is_not_used_for_highlight(self) -> None:
        self.assertTrue(regex_may_backtrack(r"(\w+\s?)+$"))
        self.assertTrue(regex_may_backtrack(r"(a*)*b"))
        self.assertFalse(regex_may_backtrack(r"(ERROR|WARN)\s+\w+"))
        self.assertEqual(_find_match_spans("a" * 40 + "!", r"(a+)+$", True, True), [])
        self.assertEqual(_find_match_spans("x ERROR y", r"ERR\w+", True, True), [(2, 7)])


if __name__ == "__main__":
    unittest.main()
