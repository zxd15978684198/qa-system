# -*- coding: utf-8 -*-
"""自动录屏：ffmpeg 录桌面 + Playwright 操作浏览器演示。
用法: python auto_record.py <段号>
"""
import subprocess, sys, time, os, signal

SEG = sys.argv[1]
OUT = f"docs/voice/rec{SEG}.mp4"

STEPS = {
 "2": ("2024 年下载量前 10 的文献", 12),
 "3": ("最近 7 天每天的检索次数", 12),
 "4": ("按学科统计文献数量和平均下载量", 12),
 "5": ("删除所有文献", 10),
 "6": ("今天天气怎么样", 10),
 "7": ("2017 年下载量前 10 的文献", 10),
}

question, hold = STEPS[SEG]
print(f"[{SEG}] 录制中：{question}")

# 启动 ffmpeg 后台录制
rec = subprocess.Popen([
    "ffmpeg","-y","-f","gdigrab","-framerate","30","-i","desktop",
    "-c:v","libx264","-preset","ultrafast","-crf","23", OUT
], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

time.sleep(2)  # 让录制稳定

# 用 Playwright 操作浏览器
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b = p.chromium.connect_over_cdp("http://127.0.0.1:9222")
    ctx = b.contexts[0]
    page = ctx.pages[0] if ctx.pages else ctx.new_page()
    page.bring_to_front()
    page.goto("http://127.0.0.1:5173/", wait_until="networkidle")
    time.sleep(1.5)
    # 清空并输入
    box = page.get_by_role("textbox").first
    box.click()
    box.fill(question)
    time.sleep(1)
    page.get_by_role("button", name="提问").click()
    print(f"[{SEG}] 已提问，等待结果...")
    page.wait_for_timeout(hold*1000)
    b.close()

time.sleep(1)
rec.send_signal(signal.CTRL_C)
rec.wait()
print(f"[{SEG}] 完成 -> {OUT}")
