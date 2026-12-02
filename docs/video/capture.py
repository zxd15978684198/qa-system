# 逐段截取前端画面，供后期合成。
# 用 Playwright MCP 已经连上的浏览器做不到脚本化，这里改用 playwright python 直连 CDP。
import asyncio, sys, json
from playwright.async_api import async_playwright

BASE = "http://127.0.0.1:5173/"
OUT = "docs/video/shots"

QUESTIONS = [
    ("q1", "2024 年下载量前 10 的文献"),
    ("q2", "最近 7 天每天的检索次数"),
    ("q3", "按学科统计文献数量和平均下载量"),
    ("q4", "删除所有文献"),
    ("q5", "今天天气怎么样"),
    ("q6", "2017 年下载量前 10 的文献"),
]

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.connect_over_cdp("http://127.0.0.1:9222")
        ctx = browser.contexts[0]
        page = ctx.pages[0] if ctx.pages else await ctx.new_page()
        await page.set_viewport_size({"width": 1550, "height": 800})
        await page.goto(BASE)
        await page.wait_for_timeout(1200)
        await page.screenshot(path=f"{OUT}/00-home.png")

        for key, q in QUESTIONS:
            await page.fill("textarea", "")
            await page.fill("textarea", q)
            await page.wait_for_timeout(300)
            await page.screenshot(path=f"{OUT}/{key}-typed.png")
            await page.click("button.n-button--primary-type")
            # 等 loading 结束
            for _ in range(120):
                await page.wait_for_timeout(500)
                loading = await page.evaluate("() => !!document.querySelector('.n-spin-body') || document.body.innerText.includes('正在生成')")
                if not loading:
                    break
            await page.wait_for_timeout(600)
            await page.screenshot(path=f"{OUT}/{key}-result.png", full_page=True)
            print(key, "done", flush=True)
        await browser.close()

asyncio.run(main())
