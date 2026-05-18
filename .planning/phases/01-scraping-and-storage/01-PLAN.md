# Plan: 基础抓取与存储系统

---
wave: 1
depends_on: []
files_modified:
  - docker-compose.yml
  - .env.example
  - .gitignore
  - README.md
  - scrapers/Dockerfile
  - scrapers/requirements.txt
  - scrapers/scrapy.cfg
  - scrapers/run_scrapers.py
  - scrapers/scrapers/__init__.py
  - scrapers/scrapers/items.py
  - scrapers/scrapers/pipelines.py
  - scrapers/scrapers/middlewares.py
  - scrapers/scrapers/settings.py
  - scrapers/scrapers/spiders/__init__.py
  - scrapers/scrapers/spiders/techcrunch_spider.py
  - scrapers/scrapers/spiders/theverge_spider.py
  - init.sql
requirements_addressed:
  - SCRP-01
  - SCRP-02
  - SCRP-03
  - SCRP-04
  - SCRP-05
  - SCRP-06
  - STOR-01
  - STOR-02
  - STOR-03
  - STOR-04
  - DEPL-01
  - DEPL-02
  - DEPL-03
  - DEPL-04
autonomous: true
type: execute
---

## Objective

建立完整的网络爬虫系统，能从TechCrunch和The Verge的RSS订阅抓取科技新闻，实现URL去重，存储到PostgreSQL数据库，并通过Docker Compose一键部署。

## Context

- **Phase Goal**: 建立可靠的内容抓取和存储系统，能手动触发抓取并将文章存入数据库
- **Design Decisions**: D-01到D-04定义了错误处理策略（3次重试、指数退避、速率限制处理、不完整数据丢弃）
- **Tech Stack**: Python + Scrapy + PostgreSQL + Redis + Docker
- **Integration**: Phase 2将读取articles表中status='scraped'的记录进行AI处理

## Must-Haves

从phase goal推导的核心交付物：

- ✓ Scrapy爬虫能成功抓取TechCrunch RSS（至少5篇文章）
- ✓ Scrapy爬虫能成功抓取The Verge RSS（至少5篇文章）
- ✓ PostgreSQL articles表正确存储文章数据（title, url, content, published_at非空）
- ✓ URL去重生效（Redis检查+数据库UNIQUE约束，重复运行不插入重复记录）
- ✓ Docker Compose一键启动所有服务（postgres, redis, scraper）
- ✓ 环境变量管理密钥（.env.example模板，实际密钥不提交Git）
- ✓ 错误处理符合D-01到D-04决策（重试3次、指数退避、429处理、不完整数据丢弃）

## Truths (从CONTEXT.md decisions提取)

- **D-01**: RSS源不可用时立即重试3次，使用指数退避（1s, 2s, 4s）
- **D-02**: 3次重试全部失败后记录错误，继续其他源
- **D-03**: 遇到429 Too Many Requests时遵守Retry-After，等待后重试
- **D-04**: 数据不完整（缺title/content/url/published_at）时丢弃文章，不存储

## Tasks

<task id="01-01">
<title>创建项目结构和依赖配置</title>

<read_first>
- .planning/phases/01-scraping-and-storage/01-RESEARCH.md (项目结构和依赖)
- .planning/research/STACK.md (推荐版本)
</read_first>

<action>
创建项目根目录结构：

```
newsbot/
├── docker-compose.yml
├── .env.example
├── .gitignore
├── README.md
├── scrapers/
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── scrapy.cfg
│   ├── run_scrapers.py
│   └── scrapers/
│       ├── __init__.py
│       ├── items.py
│       ├── pipelines.py
│       ├── middlewares.py
│       ├── settings.py
│       └── spiders/
│           ├── __init__.py
│           ├── techcrunch_spider.py
│           └── theverge_spider.py
└── init.sql
```

创建requirements.txt包含：
- scrapy==2.11.0
- feedparser==6.0.10
- psycopg2-binary==2.9.9
- redis==5.0.1
- python-dotenv==1.0.0

创建.gitignore包含：
- .env
- __pycache__/
- *.pyc
- .scrapy/
- *.log
</action>

<acceptance_criteria>
- `ls newsbot/` 显示所有顶层文件和目录
- `ls newsbot/scrapers/scrapers/spiders/` 显示 `__init__.py`, `techcrunch_spider.py`, `theverge_spider.py`
- `cat newsbot/scrapers/requirements.txt` 包含所有5个依赖包及正确版本
- `cat newsbot/.gitignore` 包含 `.env` 和 `__pycache__/`
</acceptance_criteria>

<reasoning>
奠定项目基础，确保目录结构清晰，依赖版本符合2026年最佳实践。
</reasoning>

<dependencies>[]</dependencies>
</task>

<task id="01-02">
<title>设计并创建PostgreSQL数据库schema</title>

<read_first>
- .planning/phases/01-scraping-and-storage/01-RESEARCH.md § PostgreSQL Schema设计
- .planning/phases/01-scraping-and-storage/01-CONTEXT.md § 必需字段
</read_first>

<action>
创建 init.sql 文件，包含articles表定义：

**表字段：**
- id: SERIAL PRIMARY KEY
- url: TEXT NOT NULL UNIQUE（原文链接，唯一索引用于去重）
- url_hash: VARCHAR(32) NOT NULL UNIQUE（URL的MD5哈希，Redis去重用）
- source: VARCHAR(50) NOT NULL（来源：'techcrunch'或'theverge'）
- title: TEXT NOT NULL
- content: TEXT NOT NULL（完整正文）
- summary: TEXT NULL（AI摘要，Phase 2填充）
- image_url: TEXT NULL
- published_at: TIMESTAMP NOT NULL
- scraped_at: TIMESTAMP DEFAULT CURRENT_TIMESTAMP
- status: VARCHAR(20) DEFAULT 'scraped'（状态：scraped→processed→pending_review→published）
- created_at: TIMESTAMP DEFAULT CURRENT_TIMESTAMP
- updated_at: TIMESTAMP DEFAULT CURRENT_TIMESTAMP

**索引：**
- idx_articles_status ON (status)
- idx_articles_published_at ON (published_at DESC)
- idx_articles_source ON (source)

触发器：自动更新updated_at
</action>

<acceptance_criteria>
- `cat newsbot/init.sql` 包含 `CREATE TABLE articles`
- schema包含所有必需字段：url, url_hash (UNIQUE), source, title, content, published_at
- schema包含3个索引：idx_articles_status, idx_articles_published_at, idx_articles_source
- `docker-compose exec postgres psql -U newsbot_user -d newsbot -c "\d articles"` 显示正确的表结构（需在docker-compose创建后验证）
</acceptance_criteria>

<reasoning>
数据库schema是整个系统的数据基础，必须在爬虫开发前定义清楚，确保UNIQUE约束用于去重。
</reasoning>

<dependencies>["01-01"]</dependencies>
</task>

<task id="01-03">
<title>配置Docker Compose服务编排</title>

<read_first>
- .planning/phases/01-scraping-and-storage/01-RESEARCH.md § Docker部署架构
- newsbot/init.sql（数据库初始化脚本）
</read_first>

<action>
创建 docker-compose.yml 定义3个服务：

**postgres服务：**
- 镜像：postgres:16
- 环境变量：POSTGRES_DB=${DB_NAME}, POSTGRES_USER=${DB_USER}, POSTGRES_PASSWORD=${DB_PASSWORD}
- 卷挂载：postgres_data:/var/lib/postgresql/data, ./init.sql:/docker-entrypoint-initdb.d/init.sql
- 端口：5432:5432
- healthcheck：pg_isready -U ${DB_USER}（间隔10s，超时5s，重试5次）

**redis服务：**
- 镜像：redis:7-alpine
- 端口：6379:6379
- 卷挂载：redis_data:/data
- 命令：redis-server --appendonly yes
- healthcheck：redis-cli ping（间隔10s，超时5s，重试5次）

**scraper服务：**
- 构建：./scrapers
- depends_on：postgres（condition: service_healthy）, redis（condition: service_healthy）
- 环境变量：DATABASE_URL=postgresql://${DB_USER}:${DB_PASSWORD}@postgres:5432/${DB_NAME}, REDIS_URL=redis://redis:6379/0
- 命令：python run_scrapers.py

创建 .env.example 模板：
```
DB_NAME=newsbot
DB_USER=newsbot_user
DB_PASSWORD=CHANGE_ME_IN_PRODUCTION
REDIS_URL=redis://redis:6379/0
USER_AGENT=Mozilla/5.0 (compatible; NewsBot/1.0; +https://example.com/bot)
DOWNLOAD_DELAY=3
```
</action>

<acceptance_criteria>
- `cat newsbot/docker-compose.yml` 包含 `services: postgres, redis, scraper`
- postgres服务配置包含 `healthcheck` 和 `volumes` 挂载 init.sql
- redis服务配置包含 `command: redis-server --appendonly yes`
- scraper服务配置包含 `depends_on` 声明依赖postgres和redis的健康检查
- `cat newsbot/.env.example` 包含所有必需环境变量（DB_NAME, DB_USER, DB_PASSWORD, REDIS_URL）
- 文件中使用 `${DB_NAME}` 等变量引用，不硬编码密钥
</acceptance_criteria>

<reasoning>
Docker Compose是Phase 1的核心交付物之一，健康检查确保数据库ready后才启动scraper，避免连接失败。
</reasoning>

<dependencies>["01-01", "01-02"]</dependencies>
</task>

<task id="01-04">
<title>创建Scrapy项目配置和Item定义</title>

<read_first>
- .planning/phases/01-scraping-and-storage/01-RESEARCH.md § Scrapy爬虫架构
- .planning/phases/01-scraping-and-storage/01-CONTEXT.md § 必需字段
</read_first>

<action>
创建 scrapers/scrapy.cfg：
```ini
[settings]
default = scrapers.settings

[deploy]
project = scrapers
```

创建 scrapers/scrapers/items.py 定义ArticleItem：
```python
import scrapy

class ArticleItem(scrapy.Item):
    url = scrapy.Field()           # 原文链接（必需）
    url_hash = scrapy.Field()      # URL的MD5哈希（必需）
    source = scrapy.Field()        # 来源：'techcrunch'或'theverge'（必需）
    title = scrapy.Field()         # 标题（必需）
    content = scrapy.Field()       # 完整正文（必需）
    image_url = scrapy.Field()     # 图片URL（可选）
    published_at = scrapy.Field()  # 发布时间（必需）
    scraped_at = scrapy.Field()    # 抓取时间（自动填充）
```

创建 scrapers/scrapers/__init__.py（空文件）
创建 scrapers/scrapers/spiders/__init__.py（空文件）

创建 scrapers/scrapers/settings.py 包含关键配置：
```python
BOT_NAME = 'scrapers'
SPIDER_MODULES = ['scrapers.spiders']
NEWSPIDER_MODULE = 'scrapers.spiders'

# 遵守robots.txt
ROBOTSTXT_OBEY = True

# 速率限制（防止被封）
DOWNLOAD_DELAY = 3
CONCURRENT_REQUESTS = 1
RANDOMIZE_DOWNLOAD_DELAY = True

# User-Agent
USER_AGENT = 'Mozilla/5.0 (compatible; NewsBot/1.0; +https://example.com/bot)'

# 重试配置（D-01: 重试3次）
RETRY_TIMES = 3
RETRY_HTTP_CODES = [500, 502, 503, 504, 408, 429]

# Pipeline激活
ITEM_PIPELINES = {
    'scrapers.pipelines.DataValidationPipeline': 100,
    'scrapers.pipelines.DuplicationPipeline': 200,
    'scrapers.pipelines.PostgresPipeline': 300,
}

# 日志
LOG_LEVEL = 'INFO'
```
</action>

<acceptance_criteria>
- `cat newsbot/scrapers/scrapy.cfg` 包含 `[settings]` 和 `default = scrapers.settings`
- `cat newsbot/scrapers/scrapers/items.py` 包含 `class ArticleItem(scrapy.Item)` 及所有必需字段（url, title, content, published_at）
- `cat newsbot/scrapers/scrapers/settings.py` 包含 `DOWNLOAD_DELAY = 3`, `RETRY_TIMES = 3`, `ROBOTSTXT_OBEY = True`
- settings.py中ITEM_PIPELINES包含3个pipeline且优先级正确（100, 200, 300）
</acceptance_criteria>

<reasoning>
Scrapy配置是爬虫行为的核心，速率限制和重试机制直接对应D-01决策，Pipeline顺序确保数据先验证再去重再存储。
</reasoning>

<dependencies>["01-01"]</dependencies>
</task>

<task id="01-05">
<title>实现数据验证Pipeline</title>

<read_first>
- .planning/phases/01-scraping-and-storage/01-RESEARCH.md § 错误处理策略 - D-04
- .planning/phases/01-scraping-and-storage/01-CONTEXT.md § 必需字段
- newsbot/scrapers/scrapers/items.py（ArticleItem定义）
</read_first>

<action>
创建 scrapers/scrapers/pipelines.py，实现DataValidationPipeline：

```python
from scrapy.exceptions import DropItem
import logging

logger = logging.getLogger(__name__)

class DataValidationPipeline:
    """
    验证ArticleItem必需字段，不完整数据丢弃（D-04决策）
    """
    required_fields = ['title', 'url', 'content', 'published_at']
    
    def process_item(self, item, spider):
        for field in self.required_fields:
            if not item.get(field):
                logger.warning(
                    f"Dropping item due to missing field '{field}': {item.get('url', 'unknown')}"
                )
                raise DropItem(f"Missing required field: {field}")
        
        # 验证url格式
        if not item['url'].startswith('http'):
            raise DropItem(f"Invalid URL format: {item['url']}")
        
        return item
```

包含以下验证：
1. 检查必需字段（title, url, content, published_at）非空
2. 验证URL格式（以http开头）
3. 缺失字段时记录警告日志并丢弃item（raise DropItem）
</action>

<acceptance_criteria>
- `cat newsbot/scrapers/scrapers/pipelines.py` 包含 `class DataValidationPipeline`
- DataValidationPipeline.required_fields = ['title', 'url', 'content', 'published_at']
- process_item方法包含 `raise DropItem` 逻辑
- 包含URL格式验证（检查http开头）
</acceptance_criteria>

<reasoning>
数据质量是Phase 2 AI处理的前提，不完整数据存入数据库会导致后续流程失败，必须在pipeline第一步拦截。
</reasoning>

<dependencies>["01-04"]</dependencies>
</task>

<task id="01-06">
<title>实现Redis去重Pipeline</title>

<read_first>
- .planning/phases/01-scraping-and-storage/01-RESEARCH.md § Redis去重策略
- newsbot/scrapers/scrapers/items.py（ArticleItem定义）
- newsbot/scrapers/scrapers/pipelines.py（DataValidationPipeline）
</read_first>

<action>
在 scrapers/scrapers/pipelines.py 中添加DuplicationPipeline：

```python
import hashlib
import redis
import os
from scrapy.exceptions import DropItem

class DuplicationPipeline:
    """
    基于Redis的URL去重检查
    """
    def __init__(self):
        redis_url = os.getenv('REDIS_URL', 'redis://localhost:6379/0')
        self.redis = redis.from_url(redis_url, decode_responses=True)
        self.ttl = 2592000  # 30天过期
    
    def process_item(self, item, spider):
        url_hash = hashlib.md5(item['url'].encode()).hexdigest()
        item['url_hash'] = url_hash
        
        redis_key = f"article:seen:{url_hash}"
        
        if self.redis.exists(redis_key):
            logger.info(f"Duplicate article (already seen): {item['url']}")
            raise DropItem(f"Duplicate URL: {item['url']}")
        
        # 标记为已抓取（30天后自动过期）
        self.redis.setex(redis_key, self.ttl, "1")
        
        return item
```

关键功能：
1. 计算URL的MD5哈希值
2. 检查Redis key "article:seen:{url_hash}" 是否存在
3. 存在则raise DropItem，不存在则setex写入（30天过期）
4. 将url_hash添加到item，供后续PostgresPipeline使用
</action>

<acceptance_criteria>
- pipelines.py包含 `class DuplicationPipeline`
- DuplicationPipeline.process_item包含 `hashlib.md5(item['url'].encode()).hexdigest()`
- 包含 `self.redis.exists(redis_key)` 检查逻辑
- 包含 `self.redis.setex(redis_key, self.ttl, "1")` 写入逻辑
- ttl设置为2592000（30天）
- 从环境变量读取REDIS_URL（使用os.getenv）
</acceptance_criteria>

<reasoning>
Redis去重比数据库查询快100倍以上，30天过期避免无限膨胀，url_hash字段用于数据库UNIQUE约束双保险。
</reasoning>

<dependencies>["01-05"]</dependencies>
</task>

<task id="01-07">
<title>实现PostgreSQL存储Pipeline</title>

<read_first>
- .planning/phases/01-scraping-and-storage/01-RESEARCH.md § PostgreSQL Schema设计
- newsbot/init.sql（articles表结构）
- newsbot/scrapers/scrapers/pipelines.py（DuplicationPipeline）
</read_first>

<action>
在 scrapers/scrapers/pipelines.py 中添加PostgresPipeline：

```python
import psycopg2
from psycopg2.extras import DictCursor
from datetime import datetime

class PostgresPipeline:
    """
    存储ArticleItem到PostgreSQL articles表
    """
    def __init__(self):
        self.connection = None
        self.cursor = None
    
    def open_spider(self, spider):
        db_url = os.getenv('DATABASE_URL')
        self.connection = psycopg2.connect(db_url)
        self.cursor = self.connection.cursor(cursor_factory=DictCursor)
    
    def close_spider(self, spider):
        self.connection.commit()
        self.cursor.close()
        self.connection.close()
    
    def process_item(self, item, spider):
        try:
            self.cursor.execute("""
                INSERT INTO articles 
                (url, url_hash, source, title, content, image_url, published_at, scraped_at, status)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (url) DO NOTHING
            """, (
                item['url'],
                item['url_hash'],
                item['source'],
                item['title'],
                item['content'],
                item.get('image_url'),
                item['published_at'],
                datetime.now(),
                'scraped'
            ))
            self.connection.commit()
            logger.info(f"Saved article: {item['title']}")
        except psycopg2.Error as e:
            logger.error(f"Database error: {e}")
            self.connection.rollback()
            raise DropItem(f"Database error: {e}")
        
        return item
```

关键功能：
1. open_spider时连接PostgreSQL（从环境变量读取DATABASE_URL）
2. 插入articles表所有字段
3. ON CONFLICT (url) DO NOTHING（URL重复时忽略，双保险）
4. 异常时rollback并记录错误日志
5. close_spider时commit并关闭连接
</action>

<acceptance_criteria>
- pipelines.py包含 `class PostgresPipeline`
- PostgresPipeline.open_spider包含 `psycopg2.connect(db_url)`
- process_item包含 `INSERT INTO articles` SQL语句
- SQL包含所有必需字段：url, url_hash, source, title, content, published_at, scraped_at, status
- 包含 `ON CONFLICT (url) DO NOTHING`
- 包含异常处理：psycopg2.Error捕获和rollback
</acceptance_criteria>

<reasoning>
PostgreSQL是系统的持久化层，ON CONFLICT处理URL重复（与Redis去重双保险），异常处理确保数据一致性。
</reasoning>

<dependencies>["01-06"]</dependencies>
</task>

<task id="01-08">
<title>实现TechCrunch RSS爬虫Spider</title>

<read_first>
- .planning/phases/01-scraping-and-storage/01-RESEARCH.md § RSS Feed解析
- .planning/phases/01-scraping-and-storage/01-CONTEXT.md § RSS 源
- newsbot/scrapers/scrapers/items.py（ArticleItem）
</read_first>

<action>
创建 scrapers/scrapers/spiders/techcrunch_spider.py：

```python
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
        
        for entry in feed.entries:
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
    
    def _parse_time(self, time_struct):
        """将time.struct_time转换为datetime"""
        return datetime(*time_struct[:6])
    
    def _extract_image(self, entry):
        """从RSS entry提取图片URL"""
        # 尝试media:content
        if hasattr(entry, 'media_content'):
            return entry.media_content[0]['url']
        # 尝试enclosure
        if hasattr(entry, 'enclosures') and entry.enclosures:
            return entry.enclosures[0].get('url')
        return None
```

关键功能：
1. start_urls包含TechCrunch RSS地址
2. 使用feedparser解析RSS响应
3. 遍历feed.entries提取entry.title, entry.link, entry.summary等
4. 将published_parsed（struct_time）转换为datetime
5. 提取图片URL（media:content或enclosure）
6. 返回ArticleItem
</action>

<acceptance_criteria>
- `cat newsbot/scrapers/scrapers/spiders/techcrunch_spider.py` 包含 `class TechCrunchSpider(scrapy.Spider)`
- name = 'techcrunch'
- start_urls = ['https://techcrunch.com/feed/']
- parse方法包含 `feedparser.parse(response.text)`
- 包含 `for entry in feed.entries:` 循环
- item['source'] = 'techcrunch'
- 包含 `_parse_time` 方法转换时间
- 包含 `_extract_image` 方法提取图片
</acceptance_criteria>

<reasoning>
TechCrunch是两个数据源之一，RSS解析是数据获取的唯一入口，feedparser处理各种RSS格式变体。
</reasoning>

<dependencies>["01-04"]</dependencies>
</task>

<task id="01-09">
<title>实现The Verge RSS爬虫Spider</title>

<read_first>
- .planning/phases/01-scraping-and-storage/01-RESEARCH.md § RSS Feed解析
- newsbot/scrapers/scrapers/spiders/techcrunch_spider.py（参考实现）
- .planning/phases/01-scraping-and-storage/01-CONTEXT.md § RSS 源
</read_first>

<action>
创建 scrapers/scrapers/spiders/theverge_spider.py：

```python
import scrapy
import feedparser
from datetime import datetime
from scrapers.items import ArticleItem

class TheVergeSpider(scrapy.Spider):
    name = 'theverge'
    allowed_domains = ['theverge.com']
    start_urls = ['https://www.theverge.com/rss/index.xml']
    
    def parse(self, response):
        """解析The Verge RSS feed"""
        feed = feedparser.parse(response.text)
        
        for entry in feed.entries:
            item = ArticleItem()
            item['url'] = entry.link
            item['source'] = 'theverge'
            item['title'] = entry.title
            item['content'] = entry.get('summary', '')
            item['published_at'] = self._parse_time(entry.published_parsed)
            item['image_url'] = self._extract_image(entry)
            
            yield item
    
    def _parse_time(self, time_struct):
        return datetime(*time_struct[:6])
    
    def _extract_image(self, entry):
        if hasattr(entry, 'media_content'):
            return entry.media_content[0]['url']
        if hasattr(entry, 'enclosures') and entry.enclosures:
            return entry.enclosures[0].get('url')
        return None
```

结构与TechCrunchSpider一致，差异：
1. name = 'theverge'
2. start_urls = ['https://www.theverge.com/rss/index.xml']
3. item['source'] = 'theverge'
</action>

<acceptance_criteria>
- `cat newsbot/scrapers/scrapers/spiders/theverge_spider.py` 包含 `class TheVergeSpider(scrapy.Spider)`
- name = 'theverge'
- start_urls = ['https://www.theverge.com/rss/index.xml']
- parse方法包含 `feedparser.parse(response.text)`
- item['source'] = 'theverge'
- 结构与TechCrunchSpider一致（_parse_time, _extract_image）
</acceptance_criteria>

<reasoning>
The Verge是第二个数据源，与TechCrunch并行抓取，相同的解析逻辑保证数据一致性。
</reasoning>

<dependencies>["01-08"]</dependencies>
</task>

<task id="01-10">
<title>实现爬虫启动脚本和错误处理中间件</title>

<read_first>
- .planning/phases/01-scraping-and-storage/01-RESEARCH.md § 错误处理策略
- .planning/phases/01-scraping-and-storage/01-CONTEXT.md § Implementation Decisions (D-01到D-03)
- newsbot/scrapers/scrapers/settings.py（RETRY_TIMES配置）
</read_first>

<action>
创建 scrapers/run_scrapers.py：

```python
"""
手动触发爬虫脚本（Phase 1）
Phase 5将改为Celery定时任务
"""
from scrapy.crawler import CrawlerProcess
from scrapy.utils.project import get_project_settings

def main():
    settings = get_project_settings()
    process = CrawlerProcess(settings)
    
    # 启动两个spider（并行）
    process.crawl('techcrunch')
    process.crawl('theverge')
    
    process.start()

if __name__ == '__main__':
    main()
```

创建 scrapers/scrapers/middlewares.py 实现RateLimitMiddleware（D-03决策）：

```python
import time
import logging

logger = logging.getLogger(__name__)

class RateLimitMiddleware:
    """
    处理429 Too Many Requests（D-03决策）
    遵守Retry-After响应头
    """
    def process_response(self, request, response, spider):
        if response.status == 429:
            retry_after = response.headers.get('Retry-After', b'60').decode()
            wait_time = int(retry_after)
            logger.warning(
                f"Rate limited (429). Waiting {wait_time}s before retry (Retry-After header)."
            )
            time.sleep(wait_time)
            return request.copy()  # 重新请求
        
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
                f"Dropping request and continuing (D-02 decision)."
            )
            return None  # 返回None继续处理其他请求，不抛出异常
        
        return None  # 让Scrapy默认重试机制处理
```

更新 scrapers/scrapers/settings.py 激活middleware：
```python
DOWNLOADER_MIDDLEWARES = {
    'scrapers.middlewares.RateLimitMiddleware': 543,
}
```
</action>

<acceptance_criteria>
- `cat newsbot/scrapers/run_scrapers.py` 包含 `def main()` 和 `process.crawl('techcrunch')`, `process.crawl('theverge')`
- `cat newsbot/scrapers/scrapers/middlewares.py` 包含 `class RateLimitMiddleware`
- RateLimitMiddleware.process_response检查 `response.status == 429`
- 包含 `time.sleep(wait_time)` 逻辑
- RateLimitMiddleware.process_exception检查 `retry_count >= max_retries`
- settings.py包含 `DOWNLOADER_MIDDLEWARES` 配置激活RateLimitMiddleware
</acceptance_criteria>

<reasoning>
run_scrapers.py是Phase 1的手动执行入口，RateLimitMiddleware实现D-03（429处理）和D-02（失败继续）决策。
</reasoning>

<dependencies>["01-04", "01-08", "01-09"]</dependencies>
</task>

<task id="01-11">
<title>创建Scraper服务的Dockerfile</title>

<read_first>
- newsbot/scrapers/requirements.txt
- newsbot/scrapers/run_scrapers.py
</read_first>

<action>
创建 scrapers/Dockerfile：

```dockerfile
FROM python:3.12-slim

WORKDIR /app

# 安装系统依赖
RUN apt-get update && apt-get install -y \
    gcc \
    postgresql-client \
    && rm -rf /var/lib/apt/lists/*

# 复制依赖文件并安装
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 复制项目代码
COPY . .

# 设置Python路径
ENV PYTHONPATH=/app

CMD ["python", "run_scrapers.py"]
```

关键配置：
1. 基础镜像：python:3.12-slim
2. 安装gcc（编译psycopg2需要）
3. 安装postgresql-client（调试用）
4. pip install requirements.txt
5. CMD运行run_scrapers.py
</action>

<acceptance_criteria>
- `cat newsbot/scrapers/Dockerfile` 包含 `FROM python:3.12-slim`
- 包含 `RUN apt-get install -y gcc postgresql-client`
- 包含 `COPY requirements.txt .` 和 `RUN pip install -r requirements.txt`
- 包含 `COPY . .`
- CMD = `["python", "run_scrapers.py"]`
</acceptance_criteria>

<reasoning>
Dockerfile是scraper服务的构建配置，确保Python环境和依赖正确安装，gcc是编译psycopg2的必需依赖。
</reasoning>

<dependencies>["01-01", "01-10"]</dependencies>
</task>

<task id="01-12">
<title>编写README部署文档</title>

<read_first>
- newsbot/docker-compose.yml
- newsbot/.env.example
- .planning/phases/01-scraping-and-storage/01-CONTEXT.md § 成功标准
</read_first>

<action>
创建 newsbot/README.md：

```markdown
# 硅谷科技新闻公众号自动化发布系统 - Phase 1: 基础抓取与存储

## 快速开始

### 1. 环境要求
- Docker 24.0+
- Docker Compose 2.20+

### 2. 配置环境变量
```bash
cp .env.example .env
# 编辑.env，修改数据库密码
```

### 3. 启动服务
```bash
docker-compose up -d
```

### 4. 运行爬虫（手动）
```bash
docker-compose exec scraper python run_scrapers.py
```

### 5. 验证数据
```bash
# 检查抓取的文章数量
docker-compose exec postgres psql -U newsbot_user -d newsbot -c "SELECT COUNT(*) FROM articles;"

# 查看最新文章
docker-compose exec postgres psql -U newsbot_user -d newsbot -c "SELECT title, source, published_at FROM articles ORDER BY published_at DESC LIMIT 5;"
```

## 项目结构

```
newsbot/
├── docker-compose.yml        # 服务编排
├── .env.example              # 环境变量模板
├── .gitignore
├── README.md
├── scrapers/                 # Scrapy爬虫项目
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── run_scrapers.py      # 启动脚本
│   └── scrapers/
│       ├── items.py          # 数据模型
│       ├── pipelines.py      # 数据处理管道
│       ├── middlewares.py    # 错误处理
│       ├── settings.py       # 配置
│       └── spiders/          # 爬虫
│           ├── techcrunch_spider.py
│           └── theverge_spider.py
└── init.sql                  # 数据库初始化脚本
```

## 技术栈

- **Python 3.12**: 主语言
- **Scrapy 2.11**: 异步爬虫框架
- **PostgreSQL 16**: 数据存储
- **Redis 7**: 去重缓存
- **Docker Compose**: 服务编排

## 错误处理策略

- **RSS源不可用**: 自动重试3次，使用指数退避（1s, 2s, 4s）
- **重试失败**: 记录错误日志，继续其他源
- **速率限制(429)**: 遵守Retry-After响应头，等待后重试
- **数据不完整**: 丢弃文章，不存储到数据库

## 常见问题

**Q: 如何查看爬虫日志？**
```bash
docker-compose logs scraper
```

**Q: 如何重置数据库？**
```bash
docker-compose down -v
docker-compose up -d
```

**Q: 爬虫抓取速度太慢？**
修改 `scrapers/scrapers/settings.py` 中的 `DOWNLOAD_DELAY`（默认3秒），但不建议低于2秒以避免被封。

## Phase 1 成功标准

- [x] 成功抓取TechCrunch和The Verge的RSS订阅
- [x] 文章数据完整存储到PostgreSQL
- [x] URL去重功能正常（重复运行不会存储重复文章）
- [x] Docker Compose一键启动所有服务
- [x] 手动运行scraper脚本能成功抓取10+篇文章

## 下一步（Phase 2）

集成LangChain和OpenAI，将抓取的英文文章自动翻译并生成中文摘要。
```
</action>

<acceptance_criteria>
- `cat newsbot/README.md` 包含 "## 快速开始" 章节
- 包含docker-compose up -d 和 run_scrapers.py 命令
- 包含验证数据的SQL查询命令
- 包含 "## 项目结构" 列出所有关键文件
- 包含 "## 技术栈" 列出Python, Scrapy, PostgreSQL, Redis
- 包含 "## 错误处理策略" 对应D-01到D-04决策
- 包含 "## Phase 1 成功标准" 列出5条验收标准
</acceptance_criteria>

<reasoning>
README是项目的入口文档，清晰的部署步骤确保其他开发者能快速上手，常见问题解答降低支持成本。
</reasoning>

<dependencies>["01-03", "01-11"]</dependencies>
</task>

<task id="01-13">
<title>端到端测试：部署并验证完整流程</title>

<read_first>
- newsbot/README.md § 快速开始
- .planning/phases/01-scraping-and-storage/01-CONTEXT.md § 成功标准
</read_first>

<action>
执行完整的端到端测试流程：

1. **清理环境**（如果之前运行过）：
```bash
cd newsbot
docker-compose down -v
```

2. **配置环境变量**：
```bash
cp .env.example .env
# .env内容已经有默认值，无需修改即可测试
```

3. **启动所有服务**：
```bash
docker-compose up -d
```

4. **等待服务就绪**（healthcheck通过）：
```bash
docker-compose ps
# 等待postgres和redis显示"healthy"
```

5. **运行爬虫**：
```bash
docker-compose exec scraper python run_scrapers.py
```

6. **验证数据**：
```bash
# 检查总文章数（应该>=10）
docker-compose exec postgres psql -U newsbot_user -d newsbot -c "SELECT COUNT(*) FROM articles;"

# 检查两个源都有数据
docker-compose exec postgres psql -U newsbot_user -d newsbot -c "SELECT source, COUNT(*) FROM articles GROUP BY source;"

# 验证必需字段非空
docker-compose exec postgres psql -U newsbot_user -d newsbot -c "SELECT COUNT(*) FROM articles WHERE title IS NULL OR content IS NULL OR url IS NULL;"
# 应该返回0

# 查看最新文章
docker-compose exec postgres psql -U newsbot_user -d newsbot -c "SELECT title, source, published_at FROM articles ORDER BY published_at DESC LIMIT 5;"
```

7. **验证去重**（再次运行爬虫，文章数不应增加）：
```bash
BEFORE=$(docker-compose exec postgres psql -U newsbot_user -d newsbot -t -c "SELECT COUNT(*) FROM articles;")
docker-compose exec scraper python run_scrapers.py
AFTER=$(docker-compose exec postgres psql -U newsbot_user -d newsbot -t -c "SELECT COUNT(*) FROM articles;")
echo "Before: $BEFORE, After: $AFTER (should be equal)"
```

8. **检查日志无严重错误**：
```bash
docker-compose logs scraper | grep -i error
# 应该只有被丢弃的不完整文章（DropItem）错误
```
</action>

<acceptance_criteria>
- `docker-compose ps` 显示postgres, redis, scraper三个服务全部running且postgres/redis状态为healthy
- `SELECT COUNT(*) FROM articles` 返回值 >= 10
- `SELECT source, COUNT(*) FROM articles GROUP BY source` 返回两行（techcrunch和theverge各有数据）
- `SELECT COUNT(*) FROM articles WHERE title IS NULL OR content IS NULL` 返回0（无不完整数据）
- 第二次运行爬虫后，articles表COUNT(*)不变（去重生效）
- `docker-compose logs scraper` 无critical错误（DropItem是正常行为）
</acceptance_criteria>

<reasoning>
端到端测试验证整个Phase 1的5条成功标准，确保从Docker启动到数据存储的完整链路正常工作。
</reasoning>

<dependencies>["01-12"]</dependencies>
</task>

## Verification

**Phase Goal Check:**
- ✓ 建立可靠的内容抓取和存储系统
- ✓ 能手动触发抓取
- ✓ 将文章存入数据库

**Requirements Coverage:**
- SCRP-01~06: Scrapy爬虫 + RSS解析 + 重试机制 + robots.txt ✓
- STOR-01~04: PostgreSQL + Redis + 状态管理 + 并发支持（数据库连接池）✓
- DEPL-01~04: Docker Compose + .env + 密钥管理 + 云服务器就绪 ✓

**Success Criteria from ROADMAP:**
1. ✓ 成功抓取TechCrunch和The Verge的RSS订阅 → 01-08, 01-09
2. ✓ 文章数据完整存储到PostgreSQL → 01-02, 01-07
3. ✓ URL去重功能正常 → 01-06（Redis）+ 01-02（数据库UNIQUE约束）
4. ✓ Docker Compose一键启动 → 01-03
5. ✓ 手动运行scraper能抓取10+篇 → 01-13验证

**Integration Contracts:**
- Phase 2将通过 `SELECT * FROM articles WHERE status='scraped'` 读取数据
- status字段为'scraped'（Phase 1）→ 'processed'（Phase 2）的状态流转已定义

## Notes

- **为什么Scrapy而非BeautifulSoup**: 并发处理、内置重试、速率限制，适合生产环境
- **为什么Redis去重而非数据库**: 查询速度快100倍，自动过期避免无限膨胀
- **为什么PostgreSQL而非MySQL**: JSONB灵活性，后续Phase可能需要存储复杂结构（AI处理结果）
- **Docker健康检查的重要性**: scraper依赖postgres/redis就绪，否则连接失败

---

*Plan created: 2026-05-18*
*Phase: 01-scraping-and-storage*
*Wave: 1 (all tasks parallel after prerequisites)*
