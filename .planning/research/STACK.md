# Tech Stack Research: 自动化公众号发布系统

**Research Date:** 2026-05-18

## Recommended Stack (2026)

### Backend Framework
- **Python 3.12+** (推荐)
  - 爬虫、AI 处理生态最成熟
  - 异步支持优秀（asyncio）
  - 丰富的第三方库

### Web Scraping
- **Scrapy** (推荐用于生产)
  - 异步框架，每分钟处理数千请求
  - 内置请求队列、重试、并发管理
  - 适合大规模爬取
  - 内置速率限制功能
  
- **BeautifulSoup 4** (可选，用于简单场景)
  - 静态内容解析简单直观
  - API 易学易用
  - 处理格式不规范的 HTML

### AI Content Processing
- **LangChain 0.3.0+**
  - 减少 70-80% 开发时间
  - 链式调用多个 LLM
  - 文档摘要内置方法：map_reduce, stuff, refine
  - Python 支持完善

- **OpenAI API v1.30.0+**
  - GPT-4 用于高质量翻译和摘要
  - Token 成本可控
  - 响应速度快

### WeChat Official Account SDK
- **wechatpy** (推荐)
  - GitHub: wechatpy/wechatpy
  - 第三方 Python SDK，活跃维护
  - 完整的公众号 API 支持
  - 中文文档完善
  
- **wechat-api** (备选)
  - PyPI 包，轻量级
  - 基础功能覆盖

### Task Scheduling
- **Celery** (推荐)
  - 分布式任务队列
  - 定时任务支持（Celery Beat）
  - Redis/RabbitMQ 作为消息队列
  
- **APScheduler** (备选，简单场景)
  - 轻量级定时任务
  - 无需外部依赖

### Database
- **PostgreSQL** (推荐)
  - 文章元数据存储
  - 状态管理可靠
  - JSONB 支持灵活数据结构
  
- **Redis**
  - 缓存层
  - 任务队列
  - 去重检查

### Admin Interface
- **FastAPI** (推荐)
  - 现代 Python Web 框架
  - 自动生成 API 文档
  - 异步支持
  - 类型检查

### Deployment
- **Docker + Docker Compose**
  - 标准化部署
  - 服务隔离
  - 易于在云服务器运行

- **云服务器选项**
  - 阿里云 ECS
  - 腾讯云 CVM
  - 建议配置：2 核 4GB 起步

## Anti-Pattern 警告

### ❌ 不推荐
- **Selenium/Playwright**：科技媒体网站多为静态内容，无需浏览器渲染，资源消耗大
- **直接 OpenAI API 调用**：不用 LangChain 会重复造轮子
- **轮询检查**：使用定时任务而非实时监控
- **本地文件存储**：生产环境用数据库管理状态

## Version Recommendations

| Component | Version | Why |
|-----------|---------|-----|
| Python | 3.12+ | 最新稳定版，性能优化 |
| Scrapy | 2.11+ | 2026 最新，反爬增强 |
| LangChain | 0.3.0+ | 架构重构后的稳定版 |
| OpenAI SDK | 1.30.0+ | 支持最新模型 |
| wechatpy | 1.8+ | 支持最新公众号 API |
| FastAPI | 0.110+ | 生产就绪 |

## Confidence Levels

- **Python + Scrapy**: ✓✓✓ High (业界标准)
- **LangChain + OpenAI**: ✓✓✓ High (2026 最佳实践)
- **wechatpy**: ✓✓ Medium (第三方维护，需关注更新)
- **Celery**: ✓✓✓ High (成熟的任务调度方案)
