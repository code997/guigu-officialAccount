"""The Verge RSS spider with full article page extraction."""
from scrapers.article_extractors import extract_theverge_content
from scrapers.spiders.rss_article_spider import RssArticleSpider


class TheVergeSpider(RssArticleSpider):
    name = 'theverge'
    source_name = 'theverge'
    allowed_domains = ['theverge.com', 'www.theverge.com']
    start_urls = ['https://www.theverge.com/rss/index.xml']

    def extract_content(self, response) -> str:
        return extract_theverge_content(response)
