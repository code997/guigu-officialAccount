#!/usr/bin/env python
"""
Phase 2: AI内容处理主脚本

读取status='scraped'的文章，进行AI翻译和摘要生成，更新为status='processed'
"""

import sys
import logging
import psycopg2
from datetime import datetime
from processors.summarizer import Summarizer
from processors.translator import Translator
from processors.image_handler import ImageHandler
from processors.formatter import Formatter
from processors.cost_monitor import CostMonitor
from config import (
    DATABASE_URL,
    COST_ALERT_THRESHOLD,
    PROCESS_ARTICLE_LIMIT,
    DAILY_SCRAPE_LIMIT,
)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(name)s] %(levelname)s: %(message)s'
)
logger = logging.getLogger(__name__)


class ArticleProcessor:
    """文章AI处理器"""

    def __init__(self):
        self.db_conn = psycopg2.connect(DATABASE_URL)
        self.cursor = self.db_conn.cursor()

        self.summarizer = Summarizer()
        self.translator = Translator()
        self.image_handler = ImageHandler()
        self.formatter = Formatter()
        self.cost_monitor = CostMonitor()

    def fetch_pending_articles(self):
        """获取待处理文章"""
        self.cursor.execute("""
            SELECT id, url, title, original_title, content, image_url, source
            FROM articles
            WHERE status='scraped'
            ORDER BY published_at DESC
        """)
        return self.cursor.fetchall()

    def process_article(
        self, article_id, url, title, original_title, content, image_url, source
    ):
        """处理单篇文章"""
        english_title = original_title or title
        logger.info(f"Processing article {article_id}: {english_title}")

        try:
            # 1. 生成中文摘要（基于英文标题与正文）
            summary_result = self.summarizer.generate(english_title, content)
            summary = summary_result['summary']

            # 2. 完整翻译标题（数据库保留全文；微信发表时再截断）
            title_result = self.translator.translate_title(english_title)
            translated_title = title_result['translated_title']

            # 3. 翻译全文
            translation_result = self.translator.translate(content)
            translated_content = translation_result['translated_content']

            # 4. 验证图片
            image_valid = self.image_handler.validate_image_url(image_url)
            if not image_valid:
                logger.warning(f"Image URL invalid, skipping: {image_url}")

            # 5. 格式转换
            format_result = self.formatter.format_for_wechat(translated_content)
            formatted_content = format_result['html_content']

            # 6. 计算总成本
            total_input = (
                summary_result['input_tokens']
                + title_result['input_tokens']
                + translation_result['input_tokens']
            )
            total_output = (
                summary_result['output_tokens']
                + title_result['output_tokens']
                + translation_result['output_tokens']
            )
            cost_info = self.cost_monitor.calculate_cost(total_input, total_output)

            # 7. 检查成本阈值
            self.cost_monitor.check_threshold(cost_info['cost_cny'], COST_ALERT_THRESHOLD)

            # 8. 更新数据库
            self.cursor.execute("""
                UPDATE articles
                SET title=%s,
                    summary=%s,
                    translated_content=%s,
                    status='processed',
                    input_tokens=%s,
                    output_tokens=%s,
                    processing_cost=%s,
                    processed_at=%s
                WHERE id=%s
            """, (
                translated_title,
                summary,
                translated_content,
                cost_info['input_tokens'],
                cost_info['output_tokens'],
                cost_info['cost_cny'],
                datetime.now(),
                article_id
            ))

            self.db_conn.commit()

            logger.info(f"Article {article_id} processed successfully. Cost: ¥{cost_info['cost_cny']}")
            return True

        except Exception as e:
            logger.error(f"Failed to process article {article_id}: {e}")
            self.db_conn.rollback()
            return False

    def run(self):
        """运行处理流程"""
        logger.info("Starting article processing...")

        articles = self.fetch_pending_articles()
        process_limit = PROCESS_ARTICLE_LIMIT if PROCESS_ARTICLE_LIMIT > 0 else DAILY_SCRAPE_LIMIT
        if process_limit > 0:
            articles = articles[:process_limit]
            logger.info(f"Processing limited to {process_limit} articles")
        logger.info(f"Found {len(articles)} articles to process")

        success_count = 0
        fail_count = 0

        for article in articles:
            if self.process_article(*article):
                success_count += 1
            else:
                fail_count += 1

        logger.info(f"Processing complete: {success_count} success, {fail_count} failed")

        self.cursor.close()
        self.db_conn.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.cursor:
            self.cursor.close()
        if self.db_conn:
            self.db_conn.close()


def main():
    """主入口"""
    print("=" * 60)
    print("Phase 2: AI内容处理")
    print("=" * 60)

    try:
        with ArticleProcessor() as processor:
            processor.run()
        return 0
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        return 1


if __name__ == '__main__':
    sys.exit(main())
