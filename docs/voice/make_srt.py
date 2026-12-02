# -*- coding: utf-8 -*-
"""按音频实际时长生成逐句 SRT。

用法: python docs/voice/make_srt.py <段号> [<段号>...]
"""
import io
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
VOICE = os.path.join(ROOT, "docs", "voice")


def dur(p):
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "csv=p=0", p],
        text=True,
    ).strip()
    return float(out)


def fmt(t):
    h = int(t // 3600)
    m = int(t % 3600 // 60)
    s = t % 60
    return f"{h:02d}:{m:02d}:{s:06.3f}".replace(".", ",")


def build(seg):
    mp3 = os.path.join(VOICE, f"seg{seg}.mp3")
    txt = io.open(os.path.join(VOICE, f"seg{seg}.txt"), encoding="utf-8").read().strip()
    # 按句末标点切句，再按字数比例分配时长
    sents = [x.strip() for x in re.split(r"(?<=[。！？；])", txt) if x.strip()]
    total = dur(mp3)
    chars = [len(re.sub(r"\s", "", s)) for s in sents]
    wsum = sum(chars) or 1
    t = 0.0
    blocks = []
    for i, (s, c) in enumerate(zip(sents, chars), 1):
        d = total * c / wsum
        blocks.append(f"{i}\n{fmt(t)} --> {fmt(t + d)}\n{s}\n")
        t += d
    out = os.path.join(VOICE, f"seg{seg}.srt")
    io.open(out, "w", encoding="utf-8", newline="").write("\n".join(blocks))
    print(f"{out}  {len(sents)} 句  总长 {total:.2f}s")
    return out


if __name__ == "__main__":
    for a in sys.argv[1:] or [str(i) for i in range(1, 9)]:
        build(int(a))
