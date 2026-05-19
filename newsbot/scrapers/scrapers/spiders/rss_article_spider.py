"""Base spider: RSS discovery + follow-up fetch of full article pages."""
import feedparser
from datetime import datetime

import scrapy
from parsel import Selector

from scrapers.article_extractors import extract_article_image
from scrapers.items import ArticleItem


class RssArticleSpider(scrapy.Spider):
    """Parse RSS feed, then request each article URL for full body text."""

    custom_settings = {
        'DEPTH_LIMIT': 1,
    }

    def parse(self, response):
        feed = feedparser.parse(response.text)
        self.logger.info(f"Found {len(feed.entries)} entries in {self.source_name} RSS")

        for entry in feed.entries:
            try:
                url = entry.link
                if not url:
                    continue

                meta = {
                    'title': entry.title,
                    'source': self.source_name,
                    'published_at': self._parse_time(entry.published_parsed),
                    'image_url': self._extract_image(entry),
                    'rss_summary': entry.get('summary', ''),
                }

                yield scrapy.Request(
                    url=url,
                    callback=self.parse_article,
                    meta=meta,
                    errback=self.handle_article_error,
                    dont_filter=True,
                )
            except Exception as e:
                self.logger.error(
                    f"Error enqueueing article {entry.get('link', 'unknown')}: {e}"
                )

    def parse_article(self, response):
        meta = response.meta
        content = self.extract_content(response)

        if len(content) < 300:
            rss_summary = self._clean_rss_summary(meta.get('rss_summary', ''))
            if len(rss_summary) > len(content):
                self.logger.warning(
                    f"Short body ({len(content)} chars) for {response.url}, "
                    f"falling back to RSS summary ({len(rss_summary)} chars)"
                )
                content = rss_summary

        if len(content) < 100:
            self.logger.error(
                f"Dropping article (content too short: {len(content)} chars): {response.url}"
            )
            return

        item = ArticleItem()
        item['url'] = response.url
        item['source'] = meta['source']
        item['title'] = meta.get('title') or response.css('h1::text').get('').strip()
        item['content'] = content
        item['image_url'] = (
            extract_article_image(response)
            or meta.get('image_url')
            or self._extract_og_image(response)
        )
        item['published_at'] = meta['published_at']

        self.logger.info(
            f"Extracted full article ({len(content)} chars): {item['title'][:60]}"
        )
        yield item

    def handle_article_error(self, failure):
        self.logger.error(f"Failed to fetch article page: {failure.request.url}")

    def extract_content(self, response) -> str:
        raise NotImplementedError

    def _parse_time(self, time_struct):
        if not time_struct:
            return datetime.now()
        return datetime(*time_struct[:6])

    def _extract_image(self, entry):
        if hasattr(entry, 'media_content') and entry.media_content:
            return entry.media_content[0].get('url')
        if hasattr(entry, 'enclosures') and entry.enclosures:
            return entry.enclosures[0].get('url')
        return None

    def _extract_og_image(self, response):
        og = response.css('meta[property="og:image"]::attr(content)').get()
        return og or None

    @staticmethod
    def _clean_rss_summary(summary: str) -> str:
        if not summary:
            return ''
        return ' '.join(Selector(text=summary).css('::text').getall()).strip()
