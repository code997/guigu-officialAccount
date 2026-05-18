"""
TechCrunch RSS爬虫
"""
import scrapy
import feedparser
from datetime import datetime
from scrapers.items import ArticleItem


class TechCrunchSpider(scrapy.Spider):
    name = 'techcrunch'
    allowed_domains = ['techcrunch.com']
    start_urls = ['https://techcrunch.com/feed/']

    def parse(self, response):
        """解析TechCrunch RSS feed"""
        feed = feedparser.parse(response.text)

        self.logger.info(f"Found {len(feed.entries)} entries in TechCrunch RSS")

        for entry in feed.entries:
            try:
                # 提取RSS字段
                item = ArticleItem()
                item['url'] = entry.link
                item['source'] = 'techcrunch'
                item['title'] = entry.title
                item['content'] = entry.get('summary', '')  # RSS摘要作为content
                item['published_at'] = self._parse_time(entry.published_parsed)

                # 提取图片（可选）
                item['image_url'] = self._extract_image(entry)

                yield item

            except Exception as e:
                self.logger.error(f"Error parsing entry {entry.get('link', 'unknown')}: {e}")
                continue

    def _parse_time(self, time_struct):
        """将time.struct_time转换为datetime"""
        if not time_struct:
            return datetime.now()
        return datetime(*time_struct[:6])

    def _extract_image(self, entry):
        """从RSS entry提取图片URL"""
        # 尝试media:content
        if hasattr(entry, 'media_content') and entry.media_content:
            return entry.media_content[0].get('url')

        # 尝试enclosure
        if hasattr(entry, 'enclosures') and entry.enclosures:
            return entry.enclosures[0].get('url')

        return None
