#!/usr/bin/env bash
# 逐段录制提示：每段开始前打印稿子，按回车开始/结束
set -u
cd "$(dirname "$0")/.."
for i in 1 2 3 4 5 6 7 8; do
  echo ""
  echo "==================== 第 $i 段 ===================="
  cat "docs/voice/seg$i.txt"
  echo "=================================================="
  echo "按回车开始录制第 $i 段（ffmpeg 全屏录制 20 秒后自动停）..."
  read -r _
  ffmpeg -y -f gdigrab -framerate 30 -i desktop -t 30 \
    -c:v libx264 -preset ultrafast -crf 23 \
    "docs/voice/rec$i.mp4" 2>&1 | tail -2
  echo "第 $i 段已保存 docs/voice/rec$i.mp4"
done
echo "全部录完"
