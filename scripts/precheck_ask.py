"""预检第 7 项：三句端到端。

用 urllib 而不是 curl：Windows/Git Bash 下 curl -d 传中文会被按本地编码发送，
FastAPI 报 "There was an error parsing the body"，造成假红灯。
"""

from __future__ import annotations

import json
import sys
import urllib.error
import urllib.request

BASE = "http://127.0.0.1:8000/api/ask"

CASES = [
    ("S1 2024 下载量前 10", "2024 年下载量前 10 的文献", 7, "bar"),
    ("S2 最近 7 天检索次数", "最近 7 天每天的检索次数", 7, "line"),
    ("S3 按学科统计", "按学科统计文献数量和平均下载量", 8, "bar"),
]


def ask(question: str) -> dict:
    body = json.dumps({"question": question}, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        BASE,
        data=body,
        headers={"Content-Type": "application/json; charset=utf-8"},
    )
    with urllib.request.urlopen(req, timeout=90) as resp:
        return json.loads(resp.read().decode("utf-8"))


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    failed = 0
    for label, question, want_rows, want_chart in CASES:
        try:
            data = ask(question)
            got_rows = data.get("row_count")
            got_chart = (data.get("chart") or {}).get("type")
            got = f"{got_rows}|{got_chart}"
            if got_rows == want_rows and got_chart == want_chart:
                print(f"{label:<28} OK ({got})")
            else:
                failed += 1
                print(f"{label:<28} FAIL 期望 {want_rows}|{want_chart} 实得 {got}")
                if not data.get("ok"):
                    print(f"  error: {json.dumps(data.get('error'), ensure_ascii=False)}")
        except urllib.error.HTTPError as exc:
            failed += 1
            print(f"{label:<28} FAIL HTTP {exc.code}: {exc.read().decode('utf-8', 'replace')[:200]}")
        except Exception as exc:  # noqa: BLE001
            failed += 1
            print(f"{label:<28} FAIL {type(exc).__name__}: {exc}")

    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
