# 演示视频

成片：`docs/assets/演示视频.mp4`（3 分 27 秒，1280×800，H.264 + AAC，6.2 MB）

## 内容结构

| 段 | 时长 | 画面 | 台词要点 |
| --- | --- | --- | --- |
| 片头 | 3 s | 深色标题卡 | — |
| 1 | 23 s | 首页 | 业务人员中文提问 → 模型生成 SQL → 六道只读闸门 → 只读账号执行 → 表格图表 |
| 2 | 30 s | 2024 年下载量前 10 | 元信息卡、柱状图、中文列头、调试区、LIMIT 上限语义 |
| 3 | 31 s | 最近 7 天检索次数 | 折线图七个点、自然日口径、验收只断言日期点不断言合计 |
| 4 | 23 s | 按学科统计 | 柱状图八个学科、聚合列标签推导 |
| 5 | 27 s | 删除所有文献 | 闸门拦截、顶层语句是 Delete |
| 6 | 18 s | 今天天气怎么样 | 非数据问题、模型给的原因透传到前端 |
| 7 | 15 s | 2017 年下载量前 10 | 空结果、错误码里没有「空结果」是设计决定 |
| 8 | 37 s | 收尾 | 调试区 SQL、三道闸门、只读账号兜底、已知盲区 |

## 怎么重做

配音稿在 `docs/voice/VOICEOVER.md`，逐段文本 `docs/voice/seg1.txt`…`seg8.txt`。

```bash
# 1. 生成配音（edge-tts，音色 zh-CN-YunxiNeural）
python -m edge_tts --voice zh-CN-YunxiNeural --rate=+8% \
  --file docs/voice/seg1.txt --write-media docs/voice/seg1.mp3
# …seg2 到 seg8 同理

# 2. 生成字幕
python docs/voice/make_srt.py

# 3. 录屏（Playwright 无头浏览器，按音频时长排节奏）
python docs/video/record_demo.py

# 4. 合成（视频对齐音频 + 烧字幕）
python docs/video/build_video.py

# 5. 加片头
python docs/video/add_title.py
```

## 依赖

- `ffmpeg` 8.1.2（含 libass、drawtext、libx264）
- `edge-tts` 7.4.2
- `playwright` + chromium
- 后端 `:8000`、前端 `:5173`、`qa-mysql` 容器全部就绪

## 注意

- 录屏用的是 **1280×800** 视口，不是 1920×1080。前端是 960px 居中容器，1280 宽两侧留白适中。
- 字幕用 `force_style` 设 `FontSize=9`（libass 默认 PlayResY=288，9 ≈ 屏高 3%），`BorderStyle=3` 半透明底条。
- 每段视频与音频时长不一致，`build_video.py` 会裁长补短（短则定格末帧）。
- 数据窗口会衰减：`search_log` 只覆盖导入日起 7 天，隔天重录前先跑 `precheck.sh`。
