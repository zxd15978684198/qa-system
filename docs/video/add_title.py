# -*- coding: utf-8 -*-
"""给成片加 3 秒片头标题卡。

用法: python docs/video/add_title.py
"""
import os
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
VID = os.path.join(ROOT, "docs", "video")
TMP = os.path.join(VID, "tmp")
FONT = "C\\:/Windows/Fonts/msyhbd.ttc"

TITLE = "智能问数系统"
SUB = "中文提问 → 只读 SQL → 表格与图表"
SUB2 = "MVP 演示 · 2026-12"

MAIN = os.path.join(VID, "智能问数系统-演示.mp4")
OUT = os.path.join(VID, "智能问数系统-演示-成片.mp4")


def run(args):
    p = subprocess.run(args, capture_output=True)
    if p.returncode != 0:
        print(p.stderr.decode("utf-8", "ignore")[-2500:])
        raise SystemExit(1)


def main():
    # 片头：深色底 + 三行文字，3 秒
    draw = (
        f"drawtext=fontfile='{FONT}':text='{TITLE}':"
        "fontsize=76:fontcolor=white:x=(w-text_w)/2:y=(h/2)-120,"
        f"drawtext=fontfile='{FONT}':text='{SUB}':"
        "fontsize=30:fontcolor=0x9fd8c0:x=(w-text_w)/2:y=(h/2)-10,"
        f"drawtext=fontfile='{FONT}':text='{SUB2}':"
        "fontsize=22:fontcolor=0x8a9aa8:x=(w-text_w)/2:y=(h/2)+50"
    )
    intro = os.path.join(TMP, "intro.mp4")
    run([
        "ffmpeg", "-y",
        "-f", "lavfi", "-i", "color=c=0x1b2a33:s=1280x800:d=3:r=30",
        "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
        "-vf", draw,
        "-t", "3",
        "-c:v", "libx264", "-preset", "medium", "-crf", "20",
        "-c:a", "aac", "-b:a", "160k", "-ar", "44100",
        "-shortest", "-pix_fmt", "yuv420p",
        intro,
    ])
    print("片头已生成", intro)

    lst = os.path.join(TMP, "final.txt")
    with open(lst, "w", encoding="utf-8") as f:
        f.write(f"file '{intro.replace(os.sep, '/')}'\n")
        f.write(f"file '{MAIN.replace(os.sep, '/')}'\n")

    run([
        "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", lst,
        "-c", "copy", "-movflags", "+faststart", OUT,
    ])
    d = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "csv=p=0", OUT], text=True).strip()
    print(f"成片: {OUT}")
    print(f"时长 {float(d):.1f}s  大小 {os.path.getsize(OUT)/1048576:.1f} MB")


if __name__ == "__main__":
    main()
