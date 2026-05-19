#!/usr/bin/env bash
# 每日任务：抓取最多 DAILY_SCRAPE_LIMIT 篇新文章 → AI 处理 → 待审核列表挑选发表
set -euo pipefail

cd "$(dirname "$0")/.."

export DAILY_SCRAPE_LIMIT="${DAILY_SCRAPE_LIMIT:-10}"
export PROCESS_ARTICLE_LIMIT="${PROCESS_ARTICLE_LIMIT:-10}"

echo "==> 1/2 抓取新文章（每日上限 ${DAILY_SCRAPE_LIMIT} 篇）"
docker compose exec scraper python run_scrapers.py

echo "==> 2/2 AI 翻译与摘要（最多 ${PROCESS_ARTICLE_LIMIT} 篇）"
docker compose exec processor python process_articles.py

echo "==> 完成。打开 http://localhost:3000 在「待审核」中挑选要发的文章。"
