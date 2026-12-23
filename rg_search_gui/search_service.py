"""Search execution helpers for RG Search GUI."""

from __future__ import annotations

import json
import os
import re
import subprocess
import threading
import time
from pathlib import Path

from rg_search_gui.models import SearchFileResult, SearchHit, SearchOptions
from rg_search_gui.search_helpers import (
    MATCH_ALL_INCLUDE_PATTERNS,
    regex_may_backtrack,
    _clone_results,
    _matches_exclude,
    _matches_include,
    _normalize_glob,
    _sorted_results,
)

def _truncated_message(limit: int) -> str:
    return f"命中超過 {limit:,} 筆，已停止並只顯示前面的結果。請縮小資料夾、檔案類型或關鍵字。"


_STATS_SEARCHED_RE = re.compile(r"^\d+ files searched\s*$")

# rg 只認 WHATWG 編碼名稱，不認得 cp950；cp950 是 Big5 的超集，改傳 big5。
RG_ENCODING_LABELS = {"cp950": "big5"}


def _is_rg_engine(engine: str) -> bool:
    basename = os.path.basename(engine).lower()
    return basename == "rg" or basename.startswith("rg.") or basename == "rg.exe"


def _rg_encoding_passes(options: SearchOptions) -> list[str | None]:
    # Auto 時 rg 只認 UTF-8／UTF-16 BOM；查詢含中文時再用 Big5 掃一次，才找得到舊系統的 Big5 檔案。
    if options.encoding.lower() == "auto" and not options.text.isascii():
        return [None, "big5"]
    return [None]


def _iter_candidate_files(options: SearchOptions, stop_event=None):
    # 在走訪裡檢查停止：符合的檔案很少時，呼叫端要很久才拿到下一個檔案，自己檢查會太晚。
    def stopped() -> bool:
        return stop_event is not None and stop_event.is_set()

    max_bytes = options.max_file_size_mb * 1024 * 1024
    for root in options.folders:
        if options.recursive:
            for current_root, dirs, files in os.walk(root, onerror=lambda _exc: None):
                if stopped():
                    return
                current_path = Path(current_root)
                kept_dirs: list[str] = []
                for directory in dirs:
                    rel_dir = (current_path / directory).relative_to(root).as_posix()
                    if not _matches_exclude(rel_dir, directory, options.exclude_patterns):
                        kept_dirs.append(directory)
                dirs[:] = kept_dirs
                for file_name in files:
                    if stopped():
                        return
                    path = current_path / file_name
                    if _accept_file(path, root, file_name, options, max_bytes):
                        yield root, path
            continue

        try:
            children = list(root.iterdir())
        except OSError:
            continue

        for path in children:
            if stopped():
                return
            if path.is_file() and _accept_file(path, root, path.name, options, max_bytes):
                yield root, path


def _accept_file(path: Path, root: Path, name: str, options: SearchOptions, max_bytes: int) -> bool:
    relative_path = path.relative_to(root).as_posix()
    if not _matches_include(relative_path, name, options.include_patterns):
        return False
    if _matches_exclude(relative_path, name, options.exclude_patterns):
        return False
    try:
        # 與 rg 端一致：0 代表不限制大小。
        if max_bytes > 0 and path.stat().st_size > max_bytes:
            return False
    except OSError:
        return False
    return True


def _build_exclude_globs(pattern: str) -> list[str]:
    normalized = pattern.replace("\\", "/").strip()
    if not normalized:
        return []
    if any(char in normalized for char in "*?[]"):
        return ["-g", f"!{normalized}"]
    return ["-g", f"!**/{normalized}", "-g", f"!**/{normalized}/**"]


def _start_rg_process(
    engine_exec: str, options: SearchOptions, root: Path, encoding: str | None = None, files_only: bool = False
) -> subprocess.Popen[str]:
    # --glob-case-insensitive：Windows 檔名不分大小寫，排除 Node_Modules 也要生效。
    # --no-config：不讀 RIPGREP_CONFIG_PATH 指到的設定檔（裡面可以放 --pre 讓 rg 對每個檔案執行任意程式）。
    common = ["--no-config", "--null", "--color", "never", "--hidden", "--no-ignore", "--glob-case-insensitive"]
    if files_only:
        # 只列出符合 Include／Exclude 的檔案路徑（NUL 分隔），給「也比對檔名」用。
        cmd = [engine_exec, "--files", *common]
    else:
        # 輸出用純文字（path<NUL>行號:內容）加 --stats，不用 --json：命中上百萬行時，
        # 逐行 json.loads 比 rg 本身慢 20 倍以上，是 1 萬支程式壓力測試的瓶頸。
        cmd = [engine_exec, "--line-number", "--with-filename", "--stats", *common]
        if not options.case_sensitive:
            cmd.append("--ignore-case")
        if not options.use_regex:
            cmd.append("--fixed-strings")
        if options.whole_word:
            cmd.append("--word-regexp")
        encoding = encoding or options.encoding
        if encoding.lower() != "auto":
            cmd.extend(["--encoding", RG_ENCODING_LABELS.get(encoding.lower(), encoding)])
    if options.max_file_size_mb > 0:
        cmd.extend(["--max-filesize", f"{options.max_file_size_mb}M"])
    if not options.recursive:
        cmd.extend(["--max-depth", "1"])
    for include_pattern in options.include_patterns:
        # rg 的 glob 把反斜線當跳脫字元，Windows 習慣的 src\*.java 要先轉成 src/*.java。
        normalized = _normalize_glob(include_pattern)
        if normalized and normalized not in MATCH_ALL_INCLUDE_PATTERNS:
            cmd.extend(["-g", normalized])
    for exclude_pattern in options.exclude_patterns:
        cmd.extend(_build_exclude_globs(exclude_pattern))
    if not files_only:
        # 使用 -e 與 -- 隔開查詢字串，避免以 - 開頭的文字被 rg 當成旗標。
        cmd.extend(["-e", options.text])
    cmd.extend(["--", "."])
    return subprocess.Popen(
        cmd,
        cwd=str(root),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
    )


def _terminate_on_stop(process: subprocess.Popen[str], stop_event) -> None:
    """按下停止就結束 rg。rg 還沒有輸出時，讀取端會卡在 readline／communicate，看不到 stop_event。"""
    if stop_event is None:
        return

    def watch() -> None:
        while process.poll() is None:
            if stop_event.wait(0.1):
                process.terminate()
                return

    threading.Thread(target=watch, daemon=True).start()


def _search_with_rg_stream(
    engine_exec: str,
    options: SearchOptions,
    sort_mode: str = "Matches desc",
    emit_result=None,
    stop_event=None,
    process_callback=None,
    warning_callback=None,
) -> list[SearchFileResult]:
    if options.filename_only:
        return _search_filenames_only(options, sort_mode, emit_result, stop_event, warning_callback, engine_exec)
    grouped_results: dict[str, SearchFileResult] = {}
    seen_lines: set[tuple[str, int]] = set()
    match_count = 0
    last_emit = 0.0
    passes = _rg_encoding_passes(options)
    truncated = False

    for root in options.folders:
        for encoding in passes:
            if truncated or (stop_event is not None and stop_event.is_set()):
                break
            process = _start_rg_process(engine_exec, options, root, encoding)
            _terminate_on_stop(process, stop_event)
            if process_callback is not None:
                process_callback(process)
            # stderr 必須同時讀；錯誤訊息塞滿管線後 rg 會停住，畫面就卡在「搜尋中」。
            stderr_chunks: list[str] = []
            stderr_reader = threading.Thread(
                target=lambda stream=process.stderr, sink=stderr_chunks: sink.append(stream.read() or ""),
                daemon=True,
            )
            stderr_reader.start()
            searched = False
            last_relative_path = ""
            full_path = root

            try:
                for raw_line in iter(process.stdout.readline, ""):
                    if stop_event is not None and stop_event.is_set():
                        try:
                            process.terminate()
                        except Exception:
                            pass
                        break
                    # 命中行一定含 NUL（檔名後面）；其餘是 --stats 的統計行，
                    # 看到「N files searched」代表 rg 有跑完。
                    relative_path, separator, rest = raw_line.partition("\0")
                    if not separator:
                        if _STATS_SEARCHED_RE.match(raw_line):
                            searched = True
                        continue
                    number, colon, content = rest.partition(":")
                    if not relative_path or not colon or not number.isdigit():
                        continue

                    # 同一檔案的命中連續輸出，只在換檔時 resolve。
                    if relative_path != last_relative_path:
                        last_relative_path = relative_path
                        full_path = (root / relative_path).resolve()
                    key = str(full_path)
                    line_number = int(number)
                    # Big5 補掃可能再次找到同一行，不重複計算。
                    if (key, line_number) in seen_lines:
                        continue
                    seen_lines.add((key, line_number))
                    result = grouped_results.get(key)
                    if result is None:
                        result = SearchFileResult(
                            source_folder=root,
                            relative_path=Path(relative_path).as_posix(),
                            full_path=full_path,
                            hits=[],
                        )
                        grouped_results[key] = result

                    result.hits.append(
                        SearchHit(
                            line_number=line_number,
                            content=content.rstrip("\r\n"),
                        )
                    )
                    match_count += 1
                    now = time.monotonic()
                    # 結果越多，複製與重畫越貴；拉長更新間隔，避免 UI 被串流更新拖垮。
                    if emit_result and now - last_emit >= min(1.0, 0.15 + len(grouped_results) / 5000):
                        emit_result(_clone_results(grouped_results.values()), match_count, relative_path)
                        last_emit = now
                    if options.max_hits and match_count >= options.max_hits:
                        truncated = True
                        try:
                            process.terminate()
                        except Exception:
                            pass
                        break
            finally:
                try:
                    process.wait()
                except Exception:
                    pass
                stderr_reader.join(timeout=5)
                if process_callback is not None:
                    process_callback(None)

            stderr = "".join(stderr_chunks).strip()
            if truncated or (stop_event is not None and stop_event.is_set()):
                break
            if process.returncode in {0, 1}:
                continue
            if searched:
                # rg 有跑完（有 summary），只是部分路徑讀不到；保留結果，改為提示。
                if warning_callback is not None and stderr:
                    warning_callback(stderr)
                continue
            if "regex parse error" in stderr:
                raise RuntimeError(f"正規表示式語法錯誤（rg 不支援 look-around 等語法）：\n{stderr}")
            raise RuntimeError(stderr or f"rg exit code {process.returncode}")

    for result in grouped_results.values():
        result.hits.sort(key=lambda hit: hit.line_number)
    results = list(grouped_results.values())
    if truncated and warning_callback is not None:
        warning_callback(_truncated_message(options.max_hits))
    if options.match_filename and not truncated and not (stop_event is not None and stop_event.is_set()):
        _add_filename_matches(results, options, stop_event, engine_exec)
    return _sorted_results(results, sort_mode)


def _search_with_python_fallback_stream(
    options: SearchOptions,
    sort_mode: str = "Matches desc",
    emit_result=None,
    stop_event=None,
    warning_callback=None,
) -> list[SearchFileResult]:
    if options.filename_only:
        return _search_filenames_only(options, sort_mode, emit_result, stop_event, warning_callback)
    truncated = False
    grouped_results: list[SearchFileResult] = []
    seen_paths: set[str] = set()
    match_count = 0
    last_emit = 0.0
    matcher = _build_matcher(options)

    for root_folder, file_path in _iter_candidate_files(options, stop_event):
        if stop_event is not None and stop_event.is_set():
            break

        hits = _search_single_file_python(file_path, matcher, options.encoding)
        if not hits:
            continue
        # 同一檔案不可出現兩次，否則結果清單以路徑當 iid 時會出錯。
        key = str(file_path.resolve())
        if key in seen_paths:
            continue
        seen_paths.add(key)

        grouped_results.append(
            SearchFileResult(
                source_folder=root_folder,
                relative_path=file_path.relative_to(root_folder).as_posix(),
                full_path=file_path,
                hits=hits,
            )
        )
        match_count += len(hits)
        now = time.monotonic()
        if emit_result and now - last_emit >= 0.15:
            emit_result(_sorted_results(grouped_results, sort_mode), match_count, file_path.name)
            last_emit = now
        if options.max_hits and match_count >= options.max_hits:
            truncated = True
            break

    if truncated and warning_callback is not None:
        warning_callback(_truncated_message(options.max_hits))
    if options.match_filename and not truncated and not (stop_event is not None and stop_event.is_set()):
        _add_filename_matches(grouped_results, options, stop_event)
    return _sorted_results(grouped_results, sort_mode)


def _candidate_files_for_names(options: SearchOptions, stop_event, engine_exec: str | None):
    """產生 (根目錄, 相對路徑) 給檔名比對。有 rg 就用 rg --files（比 Python os.walk 快很多）。"""
    if engine_exec:
        for root in options.folders:
            if stop_event is not None and stop_event.is_set():
                return
            try:
                process = _start_rg_process(engine_exec, options, root, files_only=True)
                _terminate_on_stop(process, stop_event)
                out, _err = process.communicate()
            except OSError:
                break  # 叫不動 rg 就改走 Python 走訪
            if stop_event is not None and stop_event.is_set():
                return
            if process.returncode not in {0, 1, 2}:
                break
            for rel in out.split("\0"):
                if rel:
                    yield root, Path(rel).as_posix()
        else:
            return
    for root_folder, file_path in _iter_candidate_files(options, stop_event):
        yield root_folder, file_path.relative_to(root_folder).as_posix()


def _match_names_with_rg(engine_exec: str, names: list[str], options: SearchOptions) -> set[int] | None:
    """用 rg 比對檔名（一行一個，從 stdin 餵進去），回傳符合的索引。

    跟內容搜尋同一套 regex 語法，而且 rg 是線性引擎，惡意檔名不會讓比對卡住。叫不動 rg 時回傳 None。
    """
    cmd = [engine_exec, "--no-config", "--line-number", "--no-filename", "--color", "never"]
    if not options.case_sensitive:
        cmd.append("--ignore-case")
    if not options.use_regex:
        cmd.append("--fixed-strings")
    if options.whole_word:
        cmd.append("--word-regexp")
    cmd.extend(["-e", options.text, "-"])
    # Windows 檔名不會有換行；其他系統的檔名若含換行，換成空白，避免一個檔名被拆成兩行。
    payload = "\n".join(name.replace("\n", " ").replace("\r", " ") for name in names) + "\n"
    try:
        # 用位元組餵：文字模式在 Windows 會把 \n 寫成 \r\n，regex 的 $ 就對不到檔名結尾，永遠沒有結果。
        process = subprocess.run(cmd, input=payload.encode("utf-8", "replace"), capture_output=True, check=False)
    except OSError:
        return None
    if process.returncode not in {0, 1}:
        stderr = process.stderr.decode("utf-8", "replace").strip()
        if "regex parse error" in stderr:
            raise RuntimeError(f"正規表示式語法錯誤（rg 不支援 look-around 等語法）：\n{stderr}")
        return None
    matched: set[int] = set()
    for line in process.stdout.decode("utf-8", "replace").splitlines():
        number, _, _rest = line.partition(":")
        if number.isdigit():
            matched.add(int(number) - 1)
    return matched


def _filename_matches(options: SearchOptions, stop_event=None, engine_exec: str | None = None):
    """產生 (根目錄, 相對路徑)：檔名（不含資料夾）符合關鍵字、且在 Include／Exclude 範圍內的檔案。"""
    # dict.fromkeys：去掉重複（rg 中途失敗改走 Python 時，前面的資料夾可能列過一次）。
    candidates = list(dict.fromkeys(_candidate_files_for_names(options, stop_event, engine_exec)))
    if stop_event is not None and stop_event.is_set():
        return
    names = [relative_path.rsplit("/", 1)[-1] for _root, relative_path in candidates]
    matched = _match_names_with_rg(engine_exec, names, options) if engine_exec and names else None
    if matched is None:
        matcher = _build_matcher(options)
        matched = {index for index, name in enumerate(names) if matcher(name)}
    for index in sorted(matched):
        if 0 <= index < len(candidates):
            yield candidates[index]


def _add_filename_matches(
    results: list[SearchFileResult], options: SearchOptions, stop_event=None, engine_exec: str | None = None
) -> None:
    """把檔名符合關鍵字的檔案補進結果；內容已命中的只標記 name_match。

    沿用 Include／Exclude／大小限制／遞迴設定，與內容搜尋的檔案範圍一致。
    """
    # 用（根目錄, 相對路徑）當 key，不必對每個結果呼叫 resolve()（5 萬個檔案時很慢）。
    by_key = {(str(result.source_folder), result.relative_path): result for result in results}
    for root_folder, relative_path in _filename_matches(options, stop_event, engine_exec):
        if stop_event is not None and stop_event.is_set():
            break
        key = (str(root_folder), relative_path)
        existing = by_key.get(key)
        if existing is not None:
            existing.name_match = True
            continue
        result = SearchFileResult(
            source_folder=root_folder,
            relative_path=relative_path,
            full_path=(root_folder / relative_path).resolve(),
            hits=[],
            name_match=True,
        )
        by_key[key] = result
        results.append(result)


def _search_filenames_only(
    options: SearchOptions,
    sort_mode: str = "Matches desc",
    emit_result=None,
    stop_event=None,
    warning_callback=None,
    engine_exec: str | None = None,
) -> list[SearchFileResult]:
    """只查檔名：不讀任何檔案內容，只用 rg --files（沒有 rg 就走 Python）列出範圍內的檔案再比對檔名。"""
    results: list[SearchFileResult] = []
    for root_folder, relative_path in _filename_matches(options, stop_event, engine_exec):
        if stop_event is not None and stop_event.is_set():
            break
        results.append(
            SearchFileResult(
                source_folder=root_folder,
                relative_path=relative_path,
                full_path=(root_folder / relative_path).resolve(),
                hits=[],
                name_match=True,
            )
        )
        if options.max_hits and len(results) >= options.max_hits:
            if warning_callback is not None:
                warning_callback(_truncated_message(options.max_hits))
            break
    if emit_result and results:
        emit_result(_clone_results(results), len(results), results[-1].relative_path)
    return _sorted_results(results, sort_mode)


def _search_with_grep_fallback_stream(
    options: SearchOptions,
    sort_mode: str = "Matches desc",
    emit_result=None,
    stop_event=None,
    warning_callback=None,
) -> list[SearchFileResult]:
    return _search_with_python_fallback_stream(
        options,
        sort_mode=sort_mode,
        emit_result=emit_result,
        stop_event=stop_event,
        warning_callback=warning_callback,
    )


def _iter_searchable_lines(file_path: Path, encoding: str) -> list[str]:
    candidate_encodings = [encoding] if encoding.lower() != "auto" else ["utf-8", "utf-8-sig", "cp950", "big5", "utf-16"]
    for candidate in candidate_encodings:
        try:
            with file_path.open("r", encoding=candidate) as file_handle:
                return file_handle.readlines()
        except UnicodeError:
            continue
        except OSError:
            return []
    try:
        with file_path.open("r", encoding="utf-8", errors="replace") as file_handle:
            return file_handle.readlines()
    except Exception:
        return []


def _build_matcher(options: SearchOptions):
    if options.use_regex and regex_may_backtrack(options.text):
        # 沒有 rg 時才會用 Python re；巢狀量詞遇到特定內容會回溯爆炸，整個搜尋卡住。
        raise RuntimeError("這個正規表示式有巢狀量詞（例如 (a+)+），沒有 rg 時可能卡住，請改寫或安裝 rg。")
    if options.use_regex or options.whole_word:
        flags = 0 if options.case_sensitive else re.IGNORECASE
        source = options.text if options.use_regex else re.escape(options.text)
        if options.whole_word:
            source = rf"(?<!\w)(?:{source})(?!\w)"
        pattern = re.compile(source, flags)
        if not options.use_regex:
            # 整字比對：先用便宜的子字串判斷擋掉絕大多數行，再跑 regex 確認邊界（50k 檔約快 2 倍）。
            needle = options.text if options.case_sensitive else options.text.lower()
            if options.case_sensitive:
                return lambda content: needle in content and bool(pattern.search(content))
            return lambda content: needle in content.lower() and bool(pattern.search(content))
        return lambda content: bool(pattern.search(content))

    needle = options.text if options.case_sensitive else options.text.lower()
    if options.case_sensitive:
        return lambda content: needle in content
    return lambda content: needle in content.lower()


def _search_single_file_python(file_path: Path, matcher, encoding: str) -> list[SearchHit]:
    hits: list[SearchHit] = []
    for line_number, raw_line in enumerate(_iter_searchable_lines(file_path, encoding), start=1):
        line_text = raw_line.rstrip("\r\n")
        if matcher(line_text):
            hits.append(SearchHit(line_number=line_number, content=line_text))
    return hits

