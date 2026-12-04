"""量一次搜尋的耗時、命中數與記憶體。

用法：python tools/stress_bench.py 資料夾 rg|py 關鍵字 是否比對檔名(0|1) "*.sql;*.xml"
"""
import sys, time, resource, shutil, json
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent.parent))
from pathlib import Path
from rg_search_gui.models import SearchOptions
from rg_search_gui.search_service import _search_with_rg_stream, _search_with_python_fallback_stream
root = Path(sys.argv[1]); engine, text = sys.argv[2], sys.argv[3]
mf = sys.argv[4] == "1"; inc = sys.argv[5].split(";")
opt = SearchOptions(folders=[root], include_patterns=inc, exclude_patterns=[".git"], text=text, recursive=True,
                    case_sensitive=False, use_regex=False, encoding="Auto", max_file_size_mb=10, match_filename=mf, whole_word=bool(__import__("os").environ.get("WHOLE")))
emits = []
t0 = time.perf_counter()
cb = lambda r, c, cur: emits.append(time.perf_counter() - t0)
if engine == "rg":
    res = _search_with_rg_stream(shutil.which("rg"), opt, emit_result=cb)
else:
    res = _search_with_python_fallback_stream(opt, emit_result=cb)
dt = time.perf_counter() - t0
hits = sum(len(r.hits) for r in res)
rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
print(json.dumps(dict(whole=bool(__import__("os").environ.get("WHOLE")), engine=engine, text=text, match_filename=mf, include=sys.argv[5], files=len(res), hits=hits,
                      sec=round(dt, 2), first_result=round(emits[0], 2) if emits else None, emits=len(emits), rss_mb=round(rss))))
