#!/bin/bash
# 双击启动：把浏览器请求转给本机 Magpie 路由（127.0.0.1:3425）
cd "$(dirname "$0")" || exit 1
echo "启动 MEME6 AI 桥…（关闭此窗口即停止）"
exec python3 meme6-ai-bridge.py "$@"
