"""TechCrunch RSS spider with full article page extraction."""
from scrapers.article_extractors import extract_techcrunch_content
from scrapers.spiders.rss_article_spider import RssArticleSpider


class TechCrunchSpider(RssArticleSpider):
    name = 'techcrunch'
    source_name = 'techcrunch'
    allowed_domains = ['techcrunch.com']
    start_urls = ['https://techcrunch.com/feed/']

    def extract_content(self, response) -> str:
        return extract_techcrunch_content(response)
