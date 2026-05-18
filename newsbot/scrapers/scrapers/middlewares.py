"""
Scrapy downloader middlewares for error handling and rate limiting

D-01决策：重试3次，指数退避
D-02决策：失败后继续其他请求
D-03决策：429时遵守Retry-After
"""

import time
import logging
from scrapy import signals

logger = logging.getLogger(__name__)


class RateLimitMiddleware:
    """
    处理429 Too Many Requests（D-03决策）
    遵守Retry-After响应头
    """

    @classmethod
    def from_crawler(cls, crawler):
        # This method is used by Scrapy to create your spiders.
        s = cls()
        crawler.signals.connect(s.spider_opened, signal=signals.spider_opened)
        return s

    def process_response(self, request, response, spider):
        """
        处理响应，检查429状态码
        """
        if response.status == 429:
            # 获取Retry-After响应头（秒数或HTTP日期）
            retry_after = response.headers.get('Retry-After', b'60').decode()

            try:
                wait_time = int(retry_after)
            except ValueError:
                # 如果是HTTP日期格式，默认等待60秒
                wait_time = 60

            logger.warning(
                f"Rate limited (429). Waiting {wait_time}s before retry (Retry-After header). URL: {request.url}"
            )

            time.sleep(wait_time)
            # 返回请求的副本让Scrapy重新发送
            return request.copy()

        return response

    def process_exception(self, request, exception, spider):
        """
        D-02决策：3次重试失败后记录错误，继续其他请求
        """
        retry_count = request.meta.get('retry_times', 0)
        max_retries = spider.settings.getint('RETRY_TIMES', 3)

        if retry_count >= max_retries:
            logger.error(
                f"Max retries ({max_retries}) reached for {request.url}. "
                f"Dropping request and continuing (D-02 decision). Error: {exception}"
            )
            return None  # 返回None继续处理其他请求，不抛出异常

        # 未达到最大重试次数，让Scrapy默认重试机制处理（D-01: 指数退避）
        return None

    def spider_opened(self, spider):
        logger.info(f"Spider opened: {spider.name}")
