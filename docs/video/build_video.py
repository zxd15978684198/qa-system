# -*- coding: utf-8 -*-
"""把 8 段录屏 + 配音 + 字幕合成为最终演示视频。

每段：视频对齐音频时长（长则裁、短则定格末帧）→ 叠字幕 → 混音
最后 concat 成片。

用法: python docs/video/build_video.py [--test N]
"""
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
VID = os.path.join(ROOT, "docs", "video")
RAW = os.path.join(VID, "raw")
VOICE = os.path.join(ROOT, "docs", "voice")
TMP = os.path.join(VID, "tmp")

FONT = "C\\:/Windows/Fonts/msyh.ttc"
SEGS = list(range(1, 9))


def run(args, cwd=None):
    p = subprocess.run(args, cwd=cwd, capture_output=True, text=True)
    if p.returncode != 0:
        print("FAILED:", " ".join(args[:8]))
        print(p.stderr[-2500:])
        raise SystemExit(1)
    return p


def dur(p):
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "csv=p=0", p],
        text=True,
    ).strip()
    return float(out)


def build_seg(i):
    webm = os.path.join(RAW, f"seg{i}.webm")
    mp3 = os.path.join(VOICE, f"seg{i}.mp3")
    srt = os.path.join(VOICE, f"seg{i}.srt")
    out = os.path.join(TMP, f"seg{i}.mp4")

    vd = dur(webm)
    ad = dur(mp3)
    print(f"seg{i}: 视频 {vd:.2f}s / 音频 {ad:.2f}s", flush=True)

    # 视频短于音频：定格最后一帧补足；长于音频：裁掉
    pad = max(0.0, ad - vd + 0.15)
    trim = max(0.0, vd - ad)

    vf = []
    if trim > 0:
        vf.append(f"trim=0:{ad + 0.15:.3f}")
        vf.append("setpts=PTS-STARTPTS")
    vf.append("fps=30")
    if pad > 0:
        vf.append(f"tpad=stop_mode=clone:stop_duration={pad:.3f}")
    vf.append("scale=1280:800:flags=lanczos")
    vf.append("format=yuv420p")

    vf_chain = ",".join(vf)
    # libass 默认 PlayResY=288；FontSize 按此基准换算，9 ≈ 屏高 3%
    sub = (
        f"subtitles=seg{i}.srt:original_size=1280x800:"
        "force_style='FontName=Microsoft YaHei,FontSize=9,"
        "PrimaryColour=&H00FFFFFF,OutlineColour=&H9C000000,"
        "BorderStyle=3,Outline=2,Shadow=0,MarginV=12,Alignment=2'"
    )

    args = [
        "ffmpeg", "-y",
        "-i", webm,
        "-i", mp3,
        "-filter_complex",
        f"[0:v]{vf_chain}[v0];[v0]{sub}[v]",
        "-map", "[v]", "-map", "1:a",
        "-c:v", "libx264", "-preset", "medium", "-crf", "20",
        "-c:a", "aac", "-b:a", "160k", "-ar", "44100",
        "-shortest", "-t", f"{ad + 0.2:.3f}",
        "-movflags", "+faststart",
        out,
    ]
    run(args, cwd=VOICE)  # cwd=VOICE 让 subtitles 相对路径生效
    print(f"seg{i}: -> {out} ({dur(out):.2f}s)", flush=True)
    return out


def concat(files):
    lst = os.path.join(TMP, "list.txt")
    with open(lst, "w", encoding="utf-8") as f:
        for p in files:
            f.write(f"file '{p.replace(os.sep, '/')}'\n")
    final = os.path.join(VID, "智能问数系统-演示.mp4")
    run([
        "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", lst,
        "-c", "copy", "-movflags", "+faststart", final,
    ])
    print(f"\n成片: {final}  时长 {dur(final):.1f}s  大小 {os.path.getsize(final)/1048576:.1f} MB")
    return final


def main():
    os.makedirs(TMP, exist_ok=True)
    if "--test" in sys.argv:
        i = int(sys.argv[sys.argv.index("--test") + 1])
        build_seg(i)
        return
    files = [build_seg(i) for i in SEGS]
    concat(files)


if __name__ == "__main__":
    main()
