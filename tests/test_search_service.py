"""搜尋服務回歸測試：編碼、rg 錯誤處理、glob 與重疊根目錄。"""

from __future__ import annotations

import io
import json
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from rg_search_gui.models import SearchOptions
from rg_search_gui.search_helpers import (
    _build_context_lines,
    _dedupe_folders,
    _filter_file_results,
    _matches_exclude,
    _matches_include,
)
from rg_search_gui.search_service import (
    _search_with_python_fallback_stream,
    _search_with_rg_stream,
    _start_rg_process,
)
from rg_search_gui.settings_service import _save_settings_file


def _options(folder: Path, text: str, **overrides) -> SearchOptions:
    values = dict(
        folders=[folder],
        include_patterns=["*"],
        exclude_patterns=[],
        text=text,
        recursive=True,
        case_sensitive=False,
        use_regex=False,
        encoding="Auto",
        max_file_size_mb=10,
    )
    values.update(overrides)
    return SearchOptions(**values)


def _rg_text(matches: list[tuple[str, int, str]], searched: bool = True) -> str:
    """模擬 rg --null --line-number --stats 的輸出。"""
    body = "".join(f"{path}\0{number}:{content}\n" for path, number, content in matches)
    stats = "\n1 matches\n1 files searched\n0.001 seconds\n" if searched else ""
    return body + stats


def _fake_rg_process(stdout_text: str, stderr: str, returncode: int) -> Mock:
    process = Mock()
    process.stdout = io.StringIO(stdout_text)
    process.stderr = io.StringIO(stderr)
    process.returncode = returncode
    process.wait.return_value = returncode
    return process


class RgCommandTests(unittest.TestCase):
    def _command(self, **overrides) -> list[str]:
        options = _options(Path(r"C:\repo"), "hello", **overrides)
        with patch("rg_search_gui.search_service.subprocess.Popen") as popen:
            _start_rg_process("rg", options, Path(r"C:\repo"))
        return popen.call_args.args[0]

    def test_cp950_is_passed_to_rg_as_big5(self) -> None:
        cmd = self._command(encoding="cp950")
        self.assertEqual(cmd[cmd.index("--encoding") + 1], "big5")

    def test_include_pattern_backslash_is_converted_for_rg_glob(self) -> None:
        cmd = self._command(include_patterns=[r"src\*.java", "*.*"])
        self.assertIn("src/*.java", cmd)
        self.assertNotIn("*.*", cmd)
        self.assertIn("--glob-case-insensitive", cmd)

    def test_output_is_plain_text_not_json(self) -> None:
        cmd = self._command()
        self.assertNotIn("--json", cmd)
        self.assertIn("--null", cmd)
        self.assertIn("--stats", cmd)


class RgStreamTests(unittest.TestCase):
    def test_partial_read_errors_keep_results_and_report_warning(self) -> None:
        # rg 只要有一個路徑讀不到就回傳 2；有 summary 代表搜尋已跑完，結果要保留。
        lines = _rg_text([("a.txt", 3, "hello")])
        process = _fake_rg_process(lines, "rg: ./locked.pst: Access is denied. (os error 5)\n", 2)
        warnings: list[str] = []
        with patch("rg_search_gui.search_service.subprocess.Popen", return_value=process):
            results = _search_with_rg_stream(
                "rg", _options(Path("."), "hello"), warning_callback=warnings.append
            )

        self.assertEqual([hit.line_number for hit in results[0].hits], [3])
        self.assertIn("Access is denied", warnings[0])

    def test_content_with_colons_and_crlf_is_kept_whole(self) -> None:
        text = _rg_text([("src/A.java", 12, "  String a = \"x:y:z\";\r"), ("src/A.java", 20, "end")])
        process = _fake_rg_process(text, "", 0)
        with patch("rg_search_gui.search_service.subprocess.Popen", return_value=process):
            results = _search_with_rg_stream("rg", _options(Path("."), "x"))
        self.assertEqual([(h.line_number, h.content) for h in results[0].hits],
                         [(12, '  String a = "x:y:z";'), (20, "end")])

    def test_regex_error_without_summary_is_reported_as_failure(self) -> None:
        process = _fake_rg_process("", "rg: regex parse error:\n    (?=a)\n", 2)
        with patch("rg_search_gui.search_service.subprocess.Popen", return_value=process):
            with self.assertRaisesRegex(RuntimeError, "正規表示式語法錯誤"):
                _search_with_rg_stream("rg", _options(Path("."), "(?=a)", use_regex=True))


@unittest.skipUnless(shutil.which("rg"), "需要 rg 才能驗證實際編碼行為")
class StopTests(unittest.TestCase):
    """按停止要馬上停，不能等 rg 自己跑完（大資料夾或網路磁碟可能要好幾分鐘）。"""

    def _stop_running_search(self, output: str = "", **overrides) -> list:
        """rg 換成真的子程序：先輸出 output，然後一直沒有動靜；0.3 秒後按停止。回傳搜尋結果。"""
        code = f"import sys, time; sys.stdout.write({output!r}); sys.stdout.flush(); time.sleep(10)"
        processes: list[subprocess.Popen] = []

        def start(*_args, **_kwargs) -> subprocess.Popen:
            process = subprocess.Popen(
                [sys.executable, "-c", code], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True
            )
            self.addCleanup(process.kill)
            processes.append(process)
            return process

        stop = threading.Event()
        threading.Timer(0.3, stop.set).start()
        started = time.monotonic()
        with patch("rg_search_gui.search_service._start_rg_process", side_effect=start):
            results = _search_with_rg_stream("rg", _options(Path("."), "hello", **overrides), stop_event=stop)
        self.assertLess(time.monotonic() - started, 5)
        self.assertEqual(len(processes), 1)
        self.assertIsNotNone(processes[0].poll(), "rg 還在背景跑")
        return results

    def test_content_search_without_hits_stops_at_once(self) -> None:
        self.assertEqual(self._stop_running_search(), [])

    def test_hits_found_before_stop_are_kept(self) -> None:
        results = self._stop_running_search(_rg_text([("a.txt", 3, "hello")], searched=False))
        self.assertEqual([(r.relative_path, [h.line_number for h in r.hits]) for r in results], [("a.txt", [3])])

    def test_filename_only_search_stops_at_once(self) -> None:
        self.assertEqual(self._stop_running_search(filename_only=True), [])

    def test_python_walk_stops_even_when_no_file_matches(self) -> None:
        for recursive in (True, False):
            with self.subTest(recursive=recursive), tempfile.TemporaryDirectory() as temp_dir:
                root = Path(temp_dir)
                for folder in (root, root / "a", root / "b"):
                    folder.mkdir(exist_ok=True)
                    for number in range(3):
                        (folder / f"{number}.bin").write_bytes(b"")
                stop = threading.Event()
                checked: list[str] = []

                def not_wanted(path, *_args) -> bool:
                    checked.append(path.name)
                    stop.set()  # 看第一個檔案時按下停止
                    return False

                with patch("rg_search_gui.search_service._accept_file", side_effect=not_wanted):
                    results = _search_with_python_fallback_stream(
                        _options(root, "hello", recursive=recursive), stop_event=stop
                    )
                self.assertEqual(results, [])
                self.assertEqual(len(checked), 1)


class RgEncodingIntegrationTests(unittest.TestCase):
    def test_auto_encoding_finds_chinese_in_big5_file(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            (root / "legacy.sql").write_bytes("-- 客戶資料\nselect 1\n".encode("cp950"))
            (root / "modern.sql").write_text("-- 客戶資料\n", encoding="utf-8")

            results = _search_with_rg_stream(shutil.which("rg"), _options(root, "客戶"))

        self.assertEqual(sorted(result.full_path.name for result in results), ["legacy.sql", "modern.sql"])
        self.assertTrue(all(len(result.hits) == 1 for result in results))


class FallbackAndGlobTests(unittest.TestCase):
    def test_overlapping_roots_do_not_duplicate_results(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            (root / "src").mkdir()
            (root / "src" / "a.txt").write_text("hello\n", encoding="utf-8")

            folders = _dedupe_folders([root, root / "src", root])
            results = _search_with_python_fallback_stream(_options(root, "hello", folders=[root, root / "src"]))

        self.assertEqual(folders, [root])
        self.assertEqual(len(results), 1)

    def test_include_all_matches_files_without_extension(self) -> None:
        self.assertTrue(_matches_include("Makefile", "Makefile", ["*.*"]))
        self.assertTrue(_matches_include("src/A.JAVA", "A.JAVA", [r"src\*.java"]))

    def test_exclude_name_matches_whole_path_segment_only(self) -> None:
        self.assertTrue(_matches_exclude("pkg/Node_Modules/x.js", "x.js", ["node_modules"]))
        self.assertFalse(_matches_exclude("src/latest.py", "latest.py", ["test"]))
        self.assertFalse(_matches_exclude("contest/a.py", "a.py", ["test"]))

    def test_fallback_zero_max_size_means_unlimited(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            (root / "a.txt").write_text("hello\n", encoding="utf-8")
            results = _search_with_python_fallback_stream(_options(root, "hello", max_file_size_mb=0))
        self.assertEqual(len(results), 1)


class WholeWordTests(unittest.TestCase):
    def _tree(self, root: Path) -> None:
        (root / "a.sql").write_text("select USER_ID from t\nselect USER_ID_OLD from t\n", encoding="utf-8")

    def test_python_fallback_whole_word(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            self._tree(root)
            res = _search_with_python_fallback_stream(_options(root, "user_id", whole_word=True))
            self.assertEqual([h.line_number for h in res[0].hits], [1])
            res = _search_with_python_fallback_stream(_options(root, "user_id"))
            self.assertEqual(len(res[0].hits), 2)

    @unittest.skipUnless(shutil.which("rg"), "需要 rg")
    def test_rg_whole_word(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            self._tree(root)
            res = _search_with_rg_stream(shutil.which("rg"), _options(root, "user_id", whole_word=True))
            self.assertEqual([h.line_number for h in res[0].hits], [1])


class MapperBlockTests(unittest.TestCase):
    XML = [
        '<mapper namespace="com.x.PolicyMapper">',
        '  <select id="findA" resultType="m">',
        "    select * from policy",
        "     where id = #{id}",
        "  </select>",
        '  <update id="upB">',
        "    update policy set a = 1",
        "  </update>",
        "  <!-- 區塊外 -->",
        "</mapper>",
    ]

    def test_finds_enclosing_block_and_id(self) -> None:
        from rg_search_gui.search_helpers import find_mapper_block
        self.assertEqual(find_mapper_block(self.XML, 4), (2, 5, "com.x.PolicyMapper.findA"))
        self.assertEqual(find_mapper_block(self.XML, 7), (6, 8, "com.x.PolicyMapper.upB"))

    def test_outside_block_is_none(self) -> None:
        from rg_search_gui.search_helpers import find_mapper_block
        self.assertIsNone(find_mapper_block(self.XML, 9))
        self.assertIsNone(find_mapper_block(self.XML, 1))


class FilenameMatchTests(unittest.TestCase):
    """勾選「也比對檔名」時，檔名含關鍵字但內容沒有的檔案也要列出。"""

    def _make_tree(self, root: Path) -> None:
        (root / "POLICY_MAIN.sql").write_text("select 1 from dual\n", encoding="utf-8")
        (root / "other.sql").write_text("select * from policy_main\n", encoding="utf-8")
        (root / "policy_note.txt").write_text("nothing\n", encoding="utf-8")
        (root / "unrelated.sql").write_text("select 2\n", encoding="utf-8")

    def _check(self, results) -> None:
        by_name = {result.full_path.name: result for result in results}
        self.assertEqual(set(by_name), {"POLICY_MAIN.sql", "other.sql"})
        self.assertTrue(by_name["POLICY_MAIN.sql"].name_match)
        self.assertEqual(by_name["POLICY_MAIN.sql"].hits, [])
        self.assertFalse(by_name["other.sql"].name_match)
        self.assertEqual(len(by_name["other.sql"].hits), 1)

    def test_python_fallback_adds_filename_only_matches(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            self._make_tree(root)
            options = _options(root, "policy_main", include_patterns=["*.sql"], match_filename=True)
            self._check(_search_with_python_fallback_stream(options))

    def test_off_by_default(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            self._make_tree(root)
            results = _search_with_python_fallback_stream(_options(root, "policy_main", include_patterns=["*.sql"]))
        self.assertEqual([result.full_path.name for result in results], ["other.sql"])

    @unittest.skipUnless(shutil.which("rg"), "rg not installed")
    def test_rg_adds_filename_only_matches(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            self._make_tree(root)
            options = _options(root, "policy_main", include_patterns=["*.sql"], match_filename=True)
            self._check(_search_with_rg_stream(shutil.which("rg"), options))

    def test_filename_only_result_passes_min_hits_and_previews_file_head(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            self._make_tree(root)
            options = _options(root, "policy_main", include_patterns=["*.sql"], match_filename=True)
            results = _search_with_python_fallback_stream(options)
            visible = _filter_file_results(results, "", "All", "All", 3, "Matches desc")
            self.assertEqual([result.full_path.name for result in visible], ["POLICY_MAIN.sql"])
            context = _build_context_lines(visible[0], 7)
        self.assertEqual([line.content for line in context], ["select 1 from dual"])


class FilenameOnlyTests(unittest.TestCase):
    """勾選「只查檔名」時不讀檔案內容，只列出檔名符合的檔案。"""

    def _make_tree(self, root: Path) -> None:
        (root / "src").mkdir()
        (root / "src" / "PolicyMapper.xml").write_text("<mapper/>\n", encoding="utf-8")
        (root / "src" / "policy_service.java").write_text("class A {}\n", encoding="utf-8")
        (root / "src" / "Other.java").write_text("// PolicyMapper 在內容裡\n", encoding="utf-8")
        (root / "target").mkdir()
        (root / "target" / "PolicyMapper.xml").write_text("", encoding="utf-8")

    def _names(self, search, root: Path, **overrides) -> list[str]:
        text = overrides.pop("text", "policy")
        values = dict(include_patterns=["*.xml", "*.java"], exclude_patterns=["target"], filename_only=True)
        values.update(overrides)
        results = search(_options(root, text, **values))
        for result in results:
            self.assertEqual(result.hits, [])
            self.assertTrue(result.name_match)
        return sorted(result.relative_path for result in results)

    def _engines(self):
        yield _search_with_python_fallback_stream
        if shutil.which("rg"):
            yield lambda options: _search_with_rg_stream(shutil.which("rg"), options)

    def test_lists_only_matching_names_and_never_reads_content(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            self._make_tree(root)
            for search in self._engines():
                with self.subTest(search=search):
                    self.assertEqual(self._names(search, root), ["src/PolicyMapper.xml", "src/policy_service.java"])

    def test_case_whole_word_and_regex_options_apply_to_names(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            self._make_tree(root)
            for search in self._engines():
                with self.subTest(search=search):
                    self.assertEqual(self._names(search, root, case_sensitive=True), ["src/policy_service.java"])
                    self.assertEqual(self._names(search, root, text="mapper", whole_word=True), [])
                    self.assertEqual(
                        self._names(search, root, text=r"^Policy\w*\.xml$", use_regex=True), ["src/PolicyMapper.xml"]
                    )

    def test_python_fallback_rejects_backtracking_regex(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            self._make_tree(root)
            with self.assertRaises(RuntimeError):
                self._names(_search_with_python_fallback_stream, root, text="(a+)+$", use_regex=True)

    @unittest.skipUnless(shutil.which("rg"), "需要 rg")
    def test_rg_matches_names_with_linear_engine(self) -> None:
        # Python re 在這個 regex + 檔名上會回溯爆炸；rg 不會。
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            (root / ("a" * 40 + "!.txt")).write_text("", encoding="utf-8")
            names = self._names(
                lambda o: _search_with_rg_stream(shutil.which("rg"), o), root, text="^(a+)+$", use_regex=True,
                include_patterns=["*"], exclude_patterns=[],
            )
        self.assertEqual(names, [])


class MaxHitsTests(unittest.TestCase):
    """命中太多時要停下來並提示，不能把記憶體吃光。"""

    def _make(self, root: Path) -> None:
        for i in range(5):
            (root / f"f{i}.txt").write_text("hello\n" * 100, encoding="utf-8")

    def test_python_fallback_stops_at_cap_and_warns(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            self._make(root)
            warnings: list[str] = []
            results = _search_with_python_fallback_stream(
                _options(root, "hello", max_hits=150), warning_callback=warnings.append
            )
        total = sum(len(r.hits) for r in results)
        self.assertGreaterEqual(total, 150)
        self.assertLess(total, 500)
        self.assertIn("縮小", warnings[0])

    @unittest.skipUnless(shutil.which("rg"), "需要 rg")
    def test_rg_stops_at_cap_and_warns_without_error(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            self._make(root)
            warnings: list[str] = []
            results = _search_with_rg_stream(
                shutil.which("rg"), _options(root, "hello", max_hits=150), warning_callback=warnings.append
            )
        self.assertGreaterEqual(sum(len(r.hits) for r in results), 150)
        self.assertEqual(len(warnings), 1)

    def test_zero_means_unlimited(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            self._make(root)
            results = _search_with_python_fallback_stream(_options(root, "hello", max_hits=0))
        self.assertEqual(sum(len(r.hits) for r in results), 500)


class SettingsTests(unittest.TestCase):
    def test_save_settings_writes_file_and_reports_failure(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            settings_path = Path(temp_dir) / "settings.json"
            self.assertIsNone(_save_settings_file({"include": "*.py"}, settings_path))
            self.assertEqual(json.loads(settings_path.read_text(encoding="utf-8")), {"include": "*.py"})

            error = _save_settings_file({}, Path(temp_dir) / "missing" / "settings.json")
        self.assertIn("無法寫入設定檔", error)


if __name__ == "__main__":
    unittest.main()
