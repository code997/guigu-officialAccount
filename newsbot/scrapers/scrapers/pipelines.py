"""
Item pipelines for data validation, deduplication, and storage

Pipeline execution order (defined in settings.py):
1. DataValidationPipeline (priority 100) - 验证必需字段
2. DuplicationPipeline (priority 200) - Redis去重检查
3. PostgresPipeline (priority 300) - 存储到PostgreSQL
"""

import hashlib
import logging
import os
from datetime import datetime

import psycopg2
from psycopg2.extras import DictCursor
import redis
from scrapy.exceptions import CloseSpider, DropItem

logger = logging.getLogger(__name__)


def _daily_scrape_limit() -> int:
    return int(os.getenv('DAILY_SCRAPE_LIMIT', '10'))


def _is_refresh_mode() -> bool:
    return os.getenv('SCRAPER_REFRESH', '').lower() in ('1', 'true', 'yes')


class DataValidationPipeline:
    """
    验证ArticleItem必需字段，不完整数据丢弃（D-04决策）
    """
    required_fields = ['title', 'url', 'content', 'published_at']

    def process_item(self, item, spider):
        # 检查必需字段
        for field in self.required_fields:
            if not item.get(field):
                logger.warning(
                    f"Dropping item due to missing field '{field}': {item.get('url', 'unknown')}"
                )
                raise DropItem(f"Missing required field: {field}")

        # 验证URL格式
        if not item['url'].startswith('http'):
            raise DropItem(f"Invalid URL format: {item['url']}")

        # 验证source字段
        if item.get('source') not in ['techcrunch', 'theverge']:
            raise DropItem(f"Invalid source: {item.get('source')}")

        # 正文应为完整文章，而非仅 RSS 摘要
        min_length = int(os.getenv('MIN_ARTICLE_LENGTH', '300'))
        if len(item.get('content', '')) < min_length:
            raise DropItem(
                f"Content too short ({len(item['content'])} chars, min {min_length}): {item['url']}"
            )

        logger.debug(f"Validation passed: {item['title']} ({len(item['content'])} chars)")
        return item


class DuplicationPipeline:
    """
    基于Redis的URL去重检查（SCRAPER_REFRESH=1 时跳过，用于更新短摘要文章）
    """
    def __init__(self):
        redis_url = os.getenv('REDIS_URL', 'redis://localhost:6379/0')
        self.redis = redis.from_url(redis_url, decode_responses=True)
        self.ttl = 2592000  # 30天过期
        self.refresh = os.getenv('SCRAPER_REFRESH', '').lower() in ('1', 'true', 'yes')

    def process_item(self, item, spider):
        # 计算URL的MD5哈希
        url_hash = hashlib.md5(item['url'].encode()).hexdigest()
        item['url_hash'] = url_hash

        if self.refresh:
            logger.debug(f"Refresh mode, skipping Redis dedup: {item['url']}")
            return item

        redis_key = f"article:seen:{url_hash}"

        # 检查是否已抓取
        if self.redis.exists(redis_key):
            logger.info(f"Duplicate article (already seen): {item['url']}")
            raise DropItem(f"Duplicate URL: {item['url']}")

        # 标记为已抓取（30天后自动过期）
        self.redis.setex(redis_key, self.ttl, "1")
        logger.debug(f"Marked as seen: {item['url']}")

        return item


class DailyQuotaPipeline:
    """
    限制每日新增抓取篇数（默认 10），便于人工挑选发表。
    仅统计当日新入库 URL；刷新模式不受限。
    """

    def __init__(self):
        self.connection = None
        self.cursor = None

    def open_spider(self, spider):
        db_url = os.getenv('DATABASE_URL')
        if not db_url:
            raise Exception("DATABASE_URL environment variable not set")
        self.connection = psycopg2.connect(db_url)
        self.cursor = self.connection.cursor(cursor_factory=DictCursor)

    def close_spider(self, spider):
        if self.connection:
            self.cursor.close()
            self.connection.close()

    def _count_today_new(self) -> int:
        self.cursor.execute("""
            SELECT COUNT(*) AS cnt FROM articles
            WHERE created_at::date = CURRENT_DATE
        """)
        return int(self.cursor.fetchone()['cnt'])

    def _url_exists(self, url: str) -> bool:
        self.cursor.execute("SELECT 1 FROM articles WHERE url = %s LIMIT 1", (url,))
        return self.cursor.fetchone() is not None

    def process_item(self, item, spider):
        if _is_refresh_mode():
            return item

        limit = _daily_scrape_limit()
        if limit <= 0:
            return item

        if self._url_exists(item['url']):
            return item

        today_count = self._count_today_new()
        if today_count >= limit:
            logger.info(
                "Daily scrape quota reached (%s/%s), stopping spider %s",
                today_count,
                limit,
                spider.name,
            )
            raise CloseSpider(f"Daily scrape limit {limit} reached for today")

        return item


class PostgresPipeline:
    """
    存储ArticleItem到PostgreSQL articles表
    """
    def __init__(self):
        self.connection = None
        self.cursor = None

    def open_spider(self, spider):
        """Spider启动时连接数据库"""
        db_url = os.getenv('DATABASE_URL')
        if not db_url:
            raise Exception("DATABASE_URL environment variable not set")

        try:
            self.connection = psycopg2.connect(db_url)
            self.cursor = self.connection.cursor(cursor_factory=DictCursor)
            logger.info("Connected to PostgreSQL database")
        except psycopg2.Error as e:
            logger.error(f"Failed to connect to PostgreSQL: {e}")
            raise

    def close_spider(self, spider):
        """Spider关闭时提交并关闭连接"""
        if self.connection:
            self.connection.commit()
            self.cursor.close()
            self.connection.close()
            logger.info("Closed PostgreSQL connection")

    def process_item(self, item, spider):
        """插入文章到数据库"""
        try:
            refresh = os.getenv('SCRAPER_REFRESH', '').lower() in ('1', 'true', 'yes')
            self.cursor.execute("""
                INSERT INTO articles
                (url, url_hash, source, title, original_title, content, image_url, published_at, scraped_at, status)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (url) DO UPDATE SET
                    title = CASE
                        WHEN articles.status = 'scraped' THEN EXCLUDED.title
                        ELSE articles.title
                    END,
                    original_title = COALESCE(articles.original_title, EXCLUDED.title),
                    content = EXCLUDED.content,
                    image_url = COALESCE(EXCLUDED.image_url, articles.image_url),
                    scraped_at = EXCLUDED.scraped_at,
                    updated_at = CURRENT_TIMESTAMP
                WHERE EXCLUDED.content IS NOT NULL
                  AND (
                    %s
                    OR LENGTH(EXCLUDED.content) > COALESCE(LENGTH(articles.content), 0)
                  )
            """, (
                item['url'],
                item['url_hash'],
                item['source'],
                item['title'],
                item['title'],
                item['content'],
                item.get('image_url'),
                item['published_at'],
                datetime.now(),
                'scraped',
                refresh,
            ))

            if self.cursor.rowcount > 0:
                self.connection.commit()
                action = 'Updated' if refresh else 'Saved'
                logger.info(f"{action} article ({len(item['content'])} chars): {item['title']}")
            else:
                logger.info(f"Skipped (existing content longer): {item['url']}")

        except psycopg2.Error as e:
            logger.error(f"Database error: {e}")
            self.connection.rollback()
            raise DropItem(f"Database error: {e}")

        return item
