#!/usr/bin/env bash
# 在本机安装并拉取默认 3B 模型（macOS）
set -e

MODEL="${OLLAMA_MODEL:-qwen2.5:3b}"

if ! command -v ollama &>/dev/null; then
  echo "正在安装 Ollama..."
  brew install ollama
fi

echo "启动 Ollama 服务（若未运行）..."
if ! curl -sf http://127.0.0.1:11434/api/tags &>/dev/null; then
  ollama serve &
  sleep 3
fi

echo "拉取模型: $MODEL（约 2GB，首次较慢）..."
ollama pull "$MODEL"

echo "完成。可执行:"
echo "  cd newsbot && docker-compose up -d processor"
echo "  docker-compose exec processor python process_articles.py"
