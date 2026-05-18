# 硅谷科技新闻公众号自动化发布系统

**Phase 1: 基础抓取与存储**

自动从TechCrunch和The Verge抓取科技新闻，存储到PostgreSQL数据库，为后续AI处理和公众号发布做准备。

## 🚀 快速开始

### 环境要求

- Docker 24.0+
- Docker Compose 2.20+

### 1. 配置环境变量

```bash
cp .env.example .env
# 编辑 .env，修改数据库密码（生产环境必须修改）
```

### 2. 启动服务

```bash
docker-compose up -d
```

这将启动四个服务：
- **postgres** - PostgreSQL 16数据库
- **redis** - Redis 7缓存（用于去重）
- **scraper** - Scrapy爬虫服务
- **processor** - AI内容处理服务（Phase 2）

### 3. 运行爬虫（手动）

```bash
docker-compose exec scraper python run_scrapers.py
```

首次运行预计抓取 **10-20 篇**文章（取决于RSS更新频率）。

### 4. 验证数据

```bash
# 检查抓取的文章数量
docker-compose exec postgres psql -U newsbot_user -d newsbot -c "SELECT COUNT(*) FROM articles;"

# 查看最新文章
docker-compose exec postgres psql -U newsbot_user -d newsbot -c "SELECT title, source, published_at FROM articles ORDER BY published_at DESC LIMIT 5;"

# 验证去重（再次运行爬虫，数量应该不变）
docker-compose exec scraper python run_scrapers.py
docker-compose exec postgres psql -U newsbot_user -d newsbot -c "SELECT COUNT(*) FROM articles;"
```

## 📁 项目结构

```
newsbot/
├── docker-compose.yml        # 服务编排配置
├── .env.example              # 环境变量模板
├── .gitignore                # Git忽略规则
├── README.md                 # 本文档
├── init.sql                  # 数据库初始化脚本
├── scrapers/                 # Scrapy爬虫项目
│   ├── Dockerfile
│   ├── requirements.txt      # Python依赖
│   ├── scrapy.cfg            # Scrapy配置
│   ├── run_scrapers.py       # 爬虫启动脚本
│   └── scrapers/
│       ├── items.py          # 数据模型定义
│       ├── pipelines.py      # 数据处理管道（验证、去重、存储）
│       ├── middlewares.py    # 错误处理中间件
│       ├── settings.py       # Scrapy全局配置
│       └── spiders/          # 爬虫实现
│           ├── techcrunch_spider.py    # TechCrunch RSS爬虫
│           └── theverge_spider.py      # The Verge RSS爬虫
└── processor/                # AI内容处理项目（Phase 2）
    ├── Dockerfile
    ├── requirements.txt      # Python依赖（LangChain、OpenAI等）
    ├── config.py             # 配置管理
    ├── process_articles.py   # 主处理脚本
    └── processors/
        ├── __init__.py
        ├── summarizer.py     # 摘要生成器
        ├── translator.py     # 翻译器
        ├── image_handler.py  # 图片处理
        ├── formatter.py      # 格式转换
        └── cost_monitor.py   # 成本监控
```

## 🛠️ 技术栈

| 组件 | 版本 | 用途 |
|------|------|------|
| **Python** | 3.12 | 主语言 |
| **Scrapy** | 2.11 | 异步爬虫框架 |
| **feedparser** | 6.0 | RSS解析 |
| **PostgreSQL** | 16 | 数据存储 |
| **Redis** | 7 | 去重缓存 |
| **Docker Compose** | 2.20+ | 服务编排 |

## 🔒 错误处理策略

根据Phase 1设计决策（D-01到D-04）：

- **RSS源不可用**：自动重试3次，使用指数退避（1s, 2s, 4s）
- **重试全部失败**：记录错误日志，继续抓取其他源，不中断流程
- **速率限制 (429)**：遵守`Retry-After`响应头，等待后重试
- **数据不完整**：丢弃文章，不存储到数据库（保证数据质量）

## 📊 数据库Schema

**articles表：**

| 字段 | 类型 | 说明 |
|------|------|------|
| id | SERIAL PRIMARY KEY | 自增主键 |
| url | TEXT UNIQUE | 原文链接（唯一，用于去重） |
| url_hash | VARCHAR(32) UNIQUE | URL的MD5哈希 |
| source | VARCHAR(50) | 来源：'techcrunch'或'theverge' |
| title | TEXT | 文章标题 |
| content | TEXT | 完整正文 |
| summary | TEXT | AI生成的中文摘要（Phase 2填充） |
| translated_content | TEXT | 翻译后的中文全文（Phase 2） |
| image_url | TEXT | 图片URL（可选） |
| published_at | TIMESTAMP | 原文发布时间 |
| scraped_at | TIMESTAMP | 抓取时间 |
| input_tokens | INTEGER | AI处理输入token数（Phase 2） |
| output_tokens | INTEGER | AI处理输出token数（Phase 2） |
| processing_cost | DECIMAL(10,4) | AI处理成本/元（Phase 2） |
| processed_at | TIMESTAMP | AI处理完成时间（Phase 2） |
| status | VARCHAR(20) | 状态：scraped→processed→pending_review→published |
| created_at | TIMESTAMP | 创建时间 |
| updated_at | TIMESTAMP | 更新时间（自动触发器） |

**索引：**
- `idx_articles_status` - 按状态查询
- `idx_articles_published_at` - 按发布时间排序
- `idx_articles_source` - 按来源筛选
- `idx_articles_processed_at` - 按处理时间排序（Phase 2）

## 🐛 常见问题

### Q: 如何查看爬虫日志？

```bash
docker-compose logs scraper
```

### Q: 如何重置数据库？

```bash
docker-compose down -v
docker-compose up -d
```

⚠️ **警告**：这会删除所有数据！

### Q: 爬虫抓取速度太慢？

编辑 `scrapers/scrapers/settings.py` 中的 `DOWNLOAD_DELAY`（默认3秒）。

**不建议低于2秒**，以避免被目标网站封禁。

### Q: 如何修改抓取的新闻源？

编辑对应Spider的 `start_urls`：
- `scrapers/scrapers/spiders/techcrunch_spider.py`
- `scrapers/scrapers/spiders/theverge_spider.py`

### Q: Docker端口冲突怎么办？

编辑 `.env` 文件，修改端口映射。或修改 `docker-compose.yml` 中的 `ports` 配置。

## ✅ Phase 1 成功标准

- [x] 成功抓取TechCrunch和The Verge的RSS订阅
- [x] 文章数据（标题、正文、图片、时间）完整存储到PostgreSQL
- [x] URL去重功能正常（重复运行不会存储重复文章）
- [x] Docker Compose一键启动所有服务
- [x] 手动运行scraper脚本能成功抓取10+篇文章

## 🤖 Phase 2: AI 内容处理（已实现）

**功能：** 将抓取的英文文章翻译成中文并生成摘要

### 运行AI处理

```bash
# 前提：Phase 1已运行，数据库中有status='scraped'的文章

# 配置OpenAI API密钥
# 编辑 .env 文件，添加：
# OPENAI_API_KEY=sk-...

# 运行处理器
docker-compose exec processor python process_articles.py
```

### 验证结果

```bash
# 查看已处理的文章
docker-compose exec postgres psql -U newsbot_user -d newsbot -c "
  SELECT id, title, 
         LEFT(summary, 50) as summary_preview,
         input_tokens, output_tokens, processing_cost,
         status
  FROM articles 
  WHERE status='processed' 
  LIMIT 5;
"

# 检查成本统计
docker-compose exec postgres psql -U newsbot_user -d newsbot -c "
  SELECT 
    COUNT(*) as processed_count,
    AVG(processing_cost) as avg_cost,
    MAX(processing_cost) as max_cost
  FROM articles 
  WHERE status='processed';
"
```

### Phase 2 技术栈

- **LangChain 0.3.0**: AI pipeline框架
- **OpenAI GPT-4o-mini**: 翻译和摘要生成
- **Python markdown**: Markdown转HTML
- **成本控制**: 单篇 < ¥5，平均 ¥1-2

---

## 🔄 下一步：Phase 3

**审核与管理界面**

提供Web界面让运营者能查看、预览和管理待发布的文章。

---

## 📝 许可证

MIT License

## 🤝 贡献

欢迎提交 Issue 和 Pull Request！

---

*Last updated: 2026-05-18*
*Phase: 2 - AI 内容处理*
