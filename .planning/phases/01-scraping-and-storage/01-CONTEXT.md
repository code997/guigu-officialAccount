# Phase 1: 基础抓取与存储 - Context

**Gathered:** 2026-05-18
**Status:** Ready for planning

<domain>
## Phase Boundary

建立可靠的网络爬虫系统，从 TechCrunch 和 The Verge 的 RSS 订阅抓取科技新闻文章，解析内容（标题、正文、图片、时间），实现 URL 去重，并将数据存储到 PostgreSQL 数据库。提供 Docker Compose 配置，支持通过环境变量管理配置和密钥，能在云服务器上稳定运行。

**交付物：**
- Scrapy 爬虫项目（2 个 spider: TechCrunch + The Verge）
- PostgreSQL 数据库 schema（articles 表）
- Redis 去重系统
- Docker Compose 配置
- 环境变量配置模板（.env.example）
- 部署文档（README）

**这个阶段完成后：** 能手动运行 scraper 脚本成功抓取 10+ 篇文章并存储到数据库，为后续的 AI 处理提供数据源。

</domain>

<decisions>
## Implementation Decisions

### Error Handling Strategy
- **D-01:** RSS 源暂时不可用时（网络错误、504超时等），立即重试 3 次，使用指数退避策略（1s, 2s, 4s）
- **D-02:** 如果 3 次重试全部失败，记录错误到日志，继续抓取其他源，等待下次定时任务再试
- **D-03:** 遇到速率限制（429 Too Many Requests）时，遵守 Retry-After 响应头，等待指定时间后重试
- **D-04:** 抓取的文章数据不完整（缺少必需字段如标题、正文）时，丢弃此文章并记录错误，不存储不完整的数据

### Claude's Discretion

以下方面由 Claude 根据最佳实践决定：
- 数据库 schema 具体设计（字段类型、索引、约束）
- Redis 去重 key 的命名和过期策略
- Docker Compose 服务编排细节
- Scrapy 爬虫的具体配置（并发数、下载延迟等）
- 日志格式和级别
- 测试策略

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Project Foundation
- `.planning/PROJECT.md` — 项目背景、核心价值、约束条件
- `.planning/REQUIREMENTS.md` — v1 需求清单（SCRP-01~06, STOR-01~04, DEPL-01~04）
- `.planning/ROADMAP.md` § Phase 1 — 阶段目标、成功标准、交付物

### Research Context
- `.planning/research/STACK.md` — 推荐技术栈（Python + Scrapy + PostgreSQL + Redis + Docker）
- `.planning/research/PITFALLS.md` — 关键风险和防范措施（特别是速率限制、去重机制、密钥管理）
- `.planning/research/ARCHITECTURE.md` — 系统架构和组件划分
- `.planning/research/SUMMARY.md` — 研究综述和实施建议

</canonical_refs>

<code_context>
## Existing Code Insights

### Current State
这是一个全新项目，目前没有现有代码。从零开始构建。

### Reusable Assets
- 无 — 这是第一个阶段，将建立基础代码库

### Established Patterns
根据研究成果，应遵循以下模式：
- **责任爬虫原则（Responsible Scraping）**：遵守 robots.txt，合理速率限制（3秒间隔），使用合适的 User-Agent
- **环境变量管理**：所有密钥和配置通过 .env 文件，不提交到 Git
- **Docker 容器化**：服务隔离，一键部署
- **状态机设计**：清晰的文章状态转换（scraped → processed → pending_review → published）

### Integration Points
- Phase 2（AI 内容处理）将读取 Phase 1 存储的文章数据
- 数据库 schema 需要支持后续阶段的状态更新

</code_context>

<specifics>
## Specific Ideas

### RSS 源
- **TechCrunch RSS**: https://techcrunch.com/feed/
- **The Verge RSS**: https://www.theverge.com/rss/index.xml

### 必需字段
文章必须包含以下字段才被视为有效：
- 标题（title）
- 正文（content）
- 发布时间（published_at）
- 原文链接（url，用于去重）

图片（image_url）是可选的，缺失不影响文章有效性。

### 去重策略
使用 URL 的 MD5 哈希值作为 Redis key，检查是否已抓取。

### 成功标准
手动运行 scraper 脚本能成功抓取 10+ 篇文章，并且：
- URL 去重生效（重复运行不会存储重复文章）
- 错误处理正常（模拟网络错误时能正确重试）
- Docker Compose 一键启动所有服务

</specifics>

<deferred>
## Deferred Ideas

用户未提出超出 Phase 1 范围的想法 — 讨论聚焦在当前阶段。

以下功能属于后续阶段：
- AI 翻译和摘要 → Phase 2
- Web 审核界面 → Phase 3
- 公众号发布 → Phase 4
- 定时自动执行 → Phase 5

</deferred>

---

*Phase: 01-scraping-and-storage*
*Context gathered: 2026-05-18*
