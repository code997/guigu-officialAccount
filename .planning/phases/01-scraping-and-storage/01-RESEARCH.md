# Phase 1 Research: 基础抓取与存储

**Research Date:** 2026-05-18  
**Phase:** 01-scraping-and-storage  
**Focus:** Scrapy爬虫 + PostgreSQL + Redis + Docker部署

## Research Objective

回答："如何构建一个可靠的、负责任的网络爬虫系统，能稳定抓取TechCrunch和The Verge的RSS订阅，实现URL去重，并将数据存储到PostgreSQL？"

## Technical Approach

### 1. Scrapy爬虫架构

**选择Scrapy而非BeautifulSoup的原因：**
- 内置异步请求处理（twisted），并发效率高
- 自动管理请求队列和重试机制
- 中间件支持（下载延迟、User-Agent轮换、错误处理）
- Item Pipeline用于数据清洗和存储
- 内置速率限制（DOWNLOAD_DELAY、CONCURRENT_REQUESTS）

**Spider设计：**
```
scrapers/
├── scrapers/
│   ├── spiders/
│   │   ├── techcrunch_spider.py   # TechCrunch RSS爬虫
│   │   └── theverge_spider.py     # The Verge RSS爬虫
│   ├── items.py                    # ArticleItem定义
│   ├── pipelines.py                # 数据验证、去重、存储
│   ├── middlewares.py              # 重试、错误处理
│   └── settings.py                 # 全局配置
└── scrapy.cfg
```

**关键配置（settings.py）：**
```python
# 速率限制（防止被封）
DOWNLOAD_DELAY = 3                    # 每个请求间隔3秒
CONCURRENT_REQUESTS = 1               # 每个域名同时只有1个请求
RANDOMIZE_DOWNLOAD_DELAY = True       # 随机化延迟（2.25-3.75秒）

# User-Agent（模拟真实浏览器）
USER_AGENT = 'Mozilla/5.0 (compatible; NewsBot/1.0; +https://example.com/bot)'

# 遵守robots.txt
ROBOTSTXT_OBEY = True

# 重试机制
RETRY_TIMES = 3                       # 最多重试3次
RETRY_HTTP_CODES = [500, 502, 503, 504, 408, 429]  # 需要重试的HTTP状态码

# Pipeline激活
ITEM_PIPELINES = {
    'scrapers.pipelines.DataValidationPipeline': 100,  # 数据验证
    'scrapers.pipelines.DuplicationPipeline': 200,     # 去重检查
    'scrapers.pipelines.PostgresPipeline': 300,        # 存储到数据库
}
```

### 2. RSS Feed解析

**使用feedparser库：**
```python
import feedparser

# TechCrunch RSS: https://techcrunch.com/feed/
# The Verge RSS: https://www.theverge.com/rss/index.xml

def parse(self, response):
    feed = feedparser.parse(response.text)
    
    for entry in feed.entries:
        yield ArticleItem(
            title=entry.title,
            url=entry.link,              # 用于去重
            published_at=entry.published_parsed,
            summary=entry.summary,       # RSS摘要
            image_url=self.extract_image(entry),
        )
```

**注意事项：**
- RSS的content字段可能只是摘要，需要访问原文链接抓取完整正文
- 图片可能在`media:content`或`enclosure`标签
- 时间格式统一处理（published_parsed返回struct_time）

### 3. PostgreSQL Schema设计

**articles表：**
```sql
CREATE TABLE articles (
    id SERIAL PRIMARY KEY,
    url TEXT NOT NULL UNIQUE,           -- 原文链接（唯一索引，用于去重）
    url_hash VARCHAR(32) NOT NULL UNIQUE, -- URL的MD5哈希（Redis去重用）
    source VARCHAR(50) NOT NULL,        -- 来源（'techcrunch'或'theverge'）
    title TEXT NOT NULL,
    content TEXT NOT NULL,              -- 完整正文
    summary TEXT,                       -- AI生成的摘要（Phase 2填充）
    image_url TEXT,
    published_at TIMESTAMP NOT NULL,
    scraped_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    status VARCHAR(20) DEFAULT 'scraped',  -- 状态机：scraped→processed→pending_review→published
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 索引
CREATE INDEX idx_articles_status ON articles(status);
CREATE INDEX idx_articles_published_at ON articles(published_at DESC);
CREATE INDEX idx_articles_source ON articles(source);
```

**字段说明：**
- `url_hash`: MD5(url)，Redis去重时使用，避免存储长URL
- `status`: 状态流转（scraped→processed→pending_review→published→rejected）
- `summary`: Phase 1为NULL，Phase 2由AI生成
- `content`: Phase 1存储原始HTML，Phase 2可能格式化

**数据库配置（postgresql.conf）：**
```
max_connections = 100
shared_buffers = 256MB           # 1/4 of RAM
effective_cache_size = 1GB       # 2/3 of RAM
```

### 4. Redis去重策略

**去重Key设计：**
```python
import hashlib

def get_url_hash(url):
    return hashlib.md5(url.encode()).hexdigest()

# Redis Key: "article:seen:{url_hash}"
# 值: "1"
# 过期时间: 30天（避免无限膨胀）
```

**DuplicationPipeline：**
```python
class DuplicationPipeline:
    def process_item(self, item, spider):
        url_hash = get_url_hash(item['url'])
        
        # 检查Redis
        if self.redis.exists(f"article:seen:{url_hash}"):
            raise DropItem(f"Duplicate article: {item['url']}")
        
        # 标记已抓取
        self.redis.setex(f"article:seen:{url_hash}", 2592000, "1")  # 30天过期
        
        return item
```

**为什么用Redis而非数据库去重：**
- 查询速度快（内存操作）
- 自动过期（避免历史数据积累）
- 减轻数据库压力

### 5. 错误处理策略

**根据CONTEXT.md的决策（D-01到D-04）实现：**

**D-01: RSS源不可用时重试3次，指数退避**
```python
# settings.py
RETRY_TIMES = 3
RETRY_HTTP_CODES = [500, 502, 503, 504, 408, 429]

# middlewares.py
class RetryMiddleware:
    def process_exception(self, request, exception, spider):
        retry_count = request.meta.get('retry_count', 0)
        delay = 2 ** retry_count  # 1s, 2s, 4s
        time.sleep(delay)
        # ...
```

**D-02: 3次重试失败后记录错误，继续其他源**
```python
# pipelines.py
class ErrorLoggingPipeline:
    def process_spider_exception(self, response, exception, spider):
        logger.error(f"Spider {spider.name} failed: {exception}")
        # 继续处理其他请求，不中断爬虫
        return None  # 不抛出异常
```

**D-03: 429速率限制时遵守Retry-After**
```python
class RateLimitMiddleware:
    def process_response(self, request, response, spider):
        if response.status == 429:
            retry_after = response.headers.get('Retry-After', 60)
            time.sleep(int(retry_after))
            return request.copy()  # 重新请求
        return response
```

**D-04: 数据不完整时丢弃**
```python
class DataValidationPipeline:
    required_fields = ['title', 'url', 'content', 'published_at']
    
    def process_item(self, item, spider):
        for field in self.required_fields:
            if not item.get(field):
                raise DropItem(f"Missing required field: {field}")
        return item
```

### 6. Docker部署架构

**docker-compose.yml：**
```yaml
version: '3.8'

services:
  postgres:
    image: postgres:16
    environment:
      POSTGRES_DB: ${DB_NAME}
      POSTGRES_USER: ${DB_USER}
      POSTGRES_PASSWORD: ${DB_PASSWORD}
    volumes:
      - postgres_data:/var/lib/postgresql/data
      - ./init.sql:/docker-entrypoint-initdb.d/init.sql
    ports:
      - "5432:5432"
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U ${DB_USER}"]
      interval: 10s
      timeout: 5s
      retries: 5

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data
    command: redis-server --appendonly yes
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 10s
      timeout: 5s
      retries: 5

  scraper:
    build: ./scrapers
    depends_on:
      postgres:
        condition: service_healthy
      redis:
        condition: service_healthy
    environment:
      DATABASE_URL: postgresql://${DB_USER}:${DB_PASSWORD}@postgres:5432/${DB_NAME}
      REDIS_URL: redis://redis:6379/0
    command: python run_scrapers.py  # 手动触发，Phase 5改为定时

volumes:
  postgres_data:
  redis_data:
```

**.env.example（密钥模板）：**
```env
# Database
DB_NAME=newsbot
DB_USER=newsbot_user
DB_PASSWORD=CHANGE_ME_IN_PRODUCTION

# Redis
REDIS_URL=redis://redis:6379/0

# Scraper Settings
USER_AGENT=Mozilla/5.0 (compatible; NewsBot/1.0; +https://example.com/bot)
DOWNLOAD_DELAY=3
```

### 7. 项目结构

```
newsbot/
├── docker-compose.yml
├── .env.example
├── .gitignore
├── README.md
├── scrapers/
│   ├── Dockerfile
│   ├── requirements.txt         # scrapy, feedparser, psycopg2, redis
│   ├── scrapy.cfg
│   ├── run_scrapers.py         # 启动脚本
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
└── init.sql                     # 数据库初始化脚本
```

## Validation Architecture

### 测试策略

**Unit Tests（单元测试）：**
- Item定义测试（ArticleItem字段验证）
- Pipeline测试（去重逻辑、数据验证逻辑）
- Middleware测试（重试、速率限制）

**Integration Tests（集成测试）：**
- Spider完整流程测试（模拟RSS响应）
- 数据库连接测试（插入、查询、去重）
- Redis去重测试

**End-to-End Tests（端到端测试）：**
- 启动Docker Compose
- 运行scraper抓取真实RSS（限制10篇）
- 验证数据存储到PostgreSQL
- 验证去重生效（第二次运行不重复存储）

**手动验证清单：**
```bash
# 1. 启动服务
docker-compose up -d

# 2. 运行爬虫
docker-compose exec scraper python run_scrapers.py

# 3. 检查数据库
docker-compose exec postgres psql -U newsbot_user -d newsbot -c "SELECT COUNT(*) FROM articles;"

# 4. 验证去重（应该返回0条新记录）
docker-compose exec scraper python run_scrapers.py
docker-compose exec postgres psql -U newsbot_user -d newsbot -c "SELECT COUNT(*) FROM articles;"

# 5. 检查日志
docker-compose logs scraper
```

### 成功标准验证

根据ROADMAP.md Phase 1的成功标准：

1. ✓ **成功抓取 TechCrunch 和 The Verge 的 RSS 订阅**
   - 验证：检查articles表中source字段包含'techcrunch'和'theverge'

2. ✓ **文章数据（标题、正文、图片、时间）完整存储到 PostgreSQL**
   - 验证：SELECT * FROM articles WHERE title IS NOT NULL AND content IS NOT NULL

3. ✓ **URL 去重功能正常（重复文章不会再次存储）**
   - 验证：运行2次爬虫，COUNT(*) 不变

4. ✓ **通过 Docker Compose 一键启动所有服务**
   - 验证：docker-compose up -d 无错误，所有服务healthy

5. ✓ **手动运行 scraper 脚本能成功抓取 10+ 篇文章**
   - 验证：COUNT(*) >= 10

## Dependencies and Prerequisites

**开发环境：**
- Python 3.12+
- Docker 24.0+
- Docker Compose 2.20+

**Python依赖（requirements.txt）：**
```
scrapy==2.11.0
feedparser==6.0.10
psycopg2-binary==2.9.9
redis==5.0.1
python-dotenv==1.0.0
```

**外部服务：**
- PostgreSQL 16（Docker镜像）
- Redis 7（Docker镜像）

**无需外部API密钥** — Phase 1 只抓取公开RSS，不涉及OpenAI或微信API

## Integration Points

**与后续阶段的接口：**

**Phase 2（AI内容处理）：**
- 读取：`SELECT * FROM articles WHERE status='scraped' ORDER BY published_at DESC`
- 写入：`UPDATE articles SET summary=?, content=?, status='processed' WHERE id=?`

**Phase 3（审核界面）：**
- 读取：`SELECT * FROM articles WHERE status='processed' OR status='pending_review'`

**Phase 4（公众号发布）：**
- 读取：`SELECT * FROM articles WHERE status='pending_review'`
- 写入：`UPDATE articles SET status='published', published_at=NOW() WHERE id=?`

## Risk Analysis

| Risk | Probability | Impact | Mitigation |
|------|------------|--------|------------|
| RSS feed格式变化 | Medium | High | 单元测试 + 错误日志 + 灵活解析 |
| 网站反爬虫（IP封禁） | Low | High | User-Agent + 速率限制 + robots.txt |
| Docker端口冲突 | Medium | Low | 使用自定义端口（.env配置） |
| 数据库磁盘满 | Low | High | 定期清理旧数据（30天以上） |
| Redis内存溢出 | Low | Medium | 设置过期时间（30天） + maxmemory-policy |

## Cost Estimates

**Phase 1成本：**
- 云服务器：¥50-100/月（2核4GB）
- 无API调用成本（Phase 2才需要OpenAI）
- 开发时间：5-7天（1个全职工程师）

**运行成本（/月）：**
- 服务器：¥50-100
- 流量：¥0（RSS流量极小）
- 总计：¥50-100/月

## Research Sources

**Scrapy最佳实践：**
- Scrapy官方文档（2026版）
- "Web Scraping Best Practices 2026"（Medium）
- "Responsible Web Scraping Guide"（GitHub）

**RSS解析：**
- feedparser文档
- RSS 2.0规范
- Atom 1.0规范

**Docker部署：**
- Docker Compose官方文档
- "Dockerizing Python Web Applications"
- PostgreSQL Docker镜像文档

**去重策略：**
- Redis官方文档
- "High-Performance URL Deduplication"
- Bloom Filter vs Hash Set比较

---

## RESEARCH COMPLETE

Phase 1研究完成。下一步：基于研究创建详细执行计划（PLAN.md）。
