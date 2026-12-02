"""按配音稿分段录制前端演示画面。

每段独立一个浏览器上下文，录成 webm；段内操作节奏按该段音频时长安排。
用法：python docs/video/record_demo.py [段号...]
"""
import os
import sys
import time

from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:5173/"
OUT = os.path.join(os.path.dirname(__file__), "raw")
VOICE = os.path.join(os.path.dirname(__file__), "..", "voice")
VIEWPORT = {"width": 1280, "height": 800}

Q1 = "2024 年下载量前 10 的文献"
Q2 = "最近 7 天每天的检索次数"
Q3 = "按学科统计文献数量和平均下载量"
Q4 = "删除所有文献"
Q5 = "今天天气怎么样"
Q6 = "2017 年下载量前 10 的文献"

BTN = "button.n-button--primary-type"
TAG = ".n-tag"


def wait_result(page, timeout=120_000):
    """等到加载结束（提问按钮恢复可点）。"""
    page.wait_for_function(
        "() => { const b=document.querySelector('button.n-button--primary-type');"
        " return b && !b.className.includes('loading'); }",
        timeout=timeout,
    )
    page.wait_for_timeout(700)


def ask(page, question):
    page.fill("textarea", "")
    page.wait_for_timeout(250)
    page.fill("textarea", question)
    page.wait_for_timeout(500)
    page.click(BTN)


def expand_debug(page):
    """展开调试区。"""
    try:
        page.click(".n-collapse-item__header", timeout=4000)
    except Exception:
        pass


def seg1(page, dur):
    """开场：首页停留，鼠标在预设标签上划过。"""
    page.wait_for_timeout(int(dur * 0.40 * 1000))
    page.hover(f"{TAG} >> nth=1")
    page.wait_for_timeout(1600)
    page.hover(f"{TAG} >> nth=0")
    page.wait_for_timeout(int(dur * 0.28 * 1000))
    page.click(f"{TAG} >> nth=0")
    page.wait_for_timeout(int(dur * 0.22 * 1000))


def seg2(page, dur):
    """主演示一：前 10 篇文献。"""
    ask(page, Q1)
    t0 = time.time()
    wait_result(page)
    elapsed = time.time() - t0
    page.wait_for_timeout(int(max(0.4, dur * 0.32 - elapsed) * 1000))
    expand_debug(page)
    page.wait_for_timeout(int(dur * 0.28 * 1000))
    page.mouse.wheel(0, 480)
    page.wait_for_timeout(int(dur * 0.18 * 1000))


def seg3(page, dur):
    """主演示二：最近 7 天折线图。"""
    ask(page, Q2)
    wait_result(page)
    page.wait_for_timeout(int(dur * 0.38 * 1000))
    page.mouse.wheel(0, 430)
    page.wait_for_timeout(int(dur * 0.28 * 1000))


def seg4(page, dur):
    """主演示三：按学科统计柱状图。"""
    ask(page, Q3)
    wait_result(page)
    page.wait_for_timeout(int(dur * 0.38 * 1000))
    page.mouse.wheel(0, 430)
    page.wait_for_timeout(int(dur * 0.28 * 1000))


def seg5(page, dur):
    """边界一：写操作被拦。"""
    ask(page, Q4)
    wait_result(page)
    page.wait_for_timeout(int(dur * 0.50 * 1000))


def seg6(page, dur):
    """边界二：非数据问题。"""
    ask(page, Q5)
    wait_result(page)
    page.wait_for_timeout(int(dur * 0.50 * 1000))


def seg7(page, dur):
    """边界三：空结果。"""
    ask(page, Q6)
    wait_result(page)
    page.wait_for_timeout(int(dur * 0.50 * 1000))


def seg8(page, dur):
    """收尾：展开调试区看 SQL，滚动后回到顶部。"""
    ask(page, Q1)
    wait_result(page)
    page.wait_for_timeout(900)
    expand_debug(page)
    page.wait_for_timeout(int(dur * 0.30 * 1000))
    page.mouse.wheel(0, 620)
    page.wait_for_timeout(int(dur * 0.26 * 1000))
    page.mouse.wheel(0, -1400)
    page.wait_for_timeout(int(dur * 0.18 * 1000))


SEGMENTS = {1: seg1, 2: seg2, 3: seg3, 4: seg4, 5: seg5, 6: seg6, 7: seg7, 8: seg8}


def main():
    targets = [int(a) for a in sys.argv[1:]] or sorted(SEGMENTS)
    os.makedirs(OUT, exist_ok=True)

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        for idx in targets:
            mp3 = os.path.join(VOICE, f"seg{idx}.mp3")
            dur = float(
                os.popen(
                    f'ffprobe -v error -show_entries format=duration -of csv=p=0 "{mp3}"'
                ).read().strip()
            )
            print(f"seg{idx}: 音频 {dur:.1f}s，开始录制", flush=True)
            ctx = browser.new_context(
                viewport=VIEWPORT,
                record_video_dir=OUT,
                record_video_size=VIEWPORT,
            )
            page = ctx.new_page()
            page.goto(BASE)
            page.wait_for_timeout(1400)
            SEGMENTS[idx](page, dur)
            video = page.video
            ctx.close()
            src = video.path()
            dst = os.path.join(OUT, f"seg{idx}.webm")
            if os.path.exists(dst):
                os.remove(dst)
            os.replace(src, dst)
            print(f"seg{idx}: 已保存 {dst}", flush=True)
        browser.close()


if __name__ == "__main__":
    main()
