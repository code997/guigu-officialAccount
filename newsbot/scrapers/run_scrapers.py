#!/usr/bin/env python
"""
手动触发爬虫脚本（Phase 1）

Phase 5将改为Celery定时任务

Usage:
    python run_scrapers.py
"""

import sys
from scrapy.crawler import CrawlerProcess
from scrapy.utils.project import get_project_settings


def main():
    """启动TechCrunch和The Verge爬虫"""
    print("=" * 60)
    print("硅谷科技新闻爬虫 - Phase 1: 基础抓取与存储")
    print("=" * 60)

    settings = get_project_settings()
    process = CrawlerProcess(settings)

    # 启动两个spider（并行）
    print("\nStarting spiders:")
    print("  - TechCrunch RSS")
    print("  - The Verge RSS")
    print()

    process.crawl('techcrunch')
    process.crawl('theverge')

    print("Running scrapers...")
    try:
        process.start()  # 阻塞直到所有爬虫完成
        print("\n" + "=" * 60)
        print("Scraping completed successfully!")
        print("=" * 60)
        return 0
    except Exception as e:
        print(f"\nError during scraping: {e}", file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
