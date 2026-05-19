#!/usr/bin/env python
"""
手动触发爬虫脚本（Phase 1）

RSS 发现文章链接后，会再请求文章页抓取完整正文。

Usage:
    python run_scrapers.py              # 仅抓取新文章（Redis 去重）
    python run_scrapers.py --refresh    # 更新已存在但正文过短的文章
    python run_scrapers.py --limit 5    # 每个站点最多保存 5 篇（调试用，与每日配额无关）

环境变量 DAILY_SCRAPE_LIMIT（默认 10）：当日新入库文章上限，两个站点合计。
"""

import argparse
import os
import sys

from scrapy.crawler import CrawlerProcess
from scrapy.utils.project import get_project_settings


def main():
    parser = argparse.ArgumentParser(description='Run TechCrunch and The Verge scrapers')
    parser.add_argument(
        '--refresh',
        action='store_true',
        help='Re-fetch articles and update DB when new content is longer (skips Redis dedup)',
    )
    parser.add_argument(
        '--limit',
        type=int,
        default=0,
        help='Max articles to save per spider (0 = no limit)',
    )
    args = parser.parse_args()

    if args.refresh:
        os.environ['SCRAPER_REFRESH'] = '1'

    daily_limit = int(os.getenv('DAILY_SCRAPE_LIMIT', '10'))

    print("=" * 60)
    print("硅谷科技新闻爬虫 - 抓取 RSS + 文章正文")
    if args.refresh:
        print("模式: 刷新（更新已有短摘要文章）")
    else:
        print(f"每日新文章上限: {daily_limit} 篇（两站合计）")
    print("=" * 60)

    settings = get_project_settings()
    if args.limit > 0:
        settings.set('CLOSESPIDER_ITEMCOUNT', args.limit)

    process = CrawlerProcess(settings)

    print("\nStarting spiders:")
    print("  - TechCrunch (RSS → full article page)")
    print("  - The Verge (RSS → full article page)")
    print()

    process.crawl('techcrunch')
    process.crawl('theverge')

    print("Running scrapers...")
    try:
        process.start()
        print("\n" + "=" * 60)
        print("Scraping completed successfully!")
        print("=" * 60)
        return 0
    except Exception as e:
        print(f"\nError during scraping: {e}", file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
