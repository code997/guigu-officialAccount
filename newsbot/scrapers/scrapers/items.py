"""
定义抓取的文章数据结构
"""
import scrapy


class ArticleItem(scrapy.Item):
    """文章Item - 抓取的文章数据"""
    url = scrapy.Field()           # 原文链接（必需，用于去重）
    url_hash = scrapy.Field()      # URL的MD5哈希（由Pipeline自动生成）
    source = scrapy.Field()        # 来源：'techcrunch'或'theverge'（必需）
    title = scrapy.Field()         # 文章标题（必需）
    content = scrapy.Field()       # 完整正文（必需）
    image_url = scrapy.Field()     # 图片URL（可选）
    published_at = scrapy.Field()  # 发布时间（必需）
    scraped_at = scrapy.Field()    # 抓取时间（自动填充）
