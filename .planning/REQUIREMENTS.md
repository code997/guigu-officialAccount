# Requirements: 硅谷科技新闻公众号自动化发布系统

**Defined:** 2026-05-18  
**Core Value:** 自动化日常内容发现和准备工作 —— 运营者无需手动浏览国外科技媒体寻找新闻

## v1 Requirements

### 内容抓取 (Scraping)

- [ ] **SCRP-01**: 系统能从 TechCrunch RSS 订阅抓取最新文章
- [ ] **SCRP-02**: 系统能从 The Verge RSS 订阅抓取最新文章
- [ ] **SCRP-03**: 系统能解析文章的标题、正文、图片、发布时间
- [ ] **SCRP-04**: 系统能通过 URL 检测并去除重复文章
- [ ] **SCRP-05**: 系统遵守 robots.txt 和合理的请求速率限制（3 秒间隔）
- [ ] **SCRP-06**: 抓取失败时能自动重试（最多 3 次，指数退避）

### AI 内容处理 (Processing)

- [ ] **PROC-01**: 系统能使用 AI 生成文章的中文摘要（200-300 字）
- [ ] **PROC-02**: 系统能将英文文章翻译成流畅的中文
- [ ] **PROC-03**: 翻译时能正确处理专业术语（AI、API、SDK 等保持英文）
- [ ] **PROC-04**: 系统能下载文章中的图片并上传到微信素材库
- [ ] **PROC-05**: 系统能将 Markdown 格式转换为微信公众号富文本格式
- [ ] **PROC-06**: 系统能监控 OpenAI API 的 token 消耗并记录成本

### 内容筛选 (Selection)

- [ ] **SLCT-01**: 系统每天能从抓取的文章中筛选出 2-3 篇推荐发布
- [ ] **SLCT-02**: 筛选标准基于文章发布时间（24 小时内）和内容质量

### 审核管理 (Review)

- [ ] **REVW-01**: 系统提供 Web 界面展示待审核文章列表
- [ ] **REVW-02**: 运营者能在界面中预览格式化后的公众号文章
- [ ] **REVW-03**: 运营者能对待审核文章执行"发布"或"拒绝"操作
- [ ] **REVW-04**: 系统能显示每篇文章的状态（已抓取/已翻译/待审核/已发布/已拒绝）
- [ ] **REVW-05**: 运营者能查看历史发布记录

### 公众号发布 (Publishing)

- [ ] **PUBL-01**: 系统能通过微信公众号 API 发布文章
- [ ] **PUBL-02**: 发布前系统能验证公众号 API 凭证（AppID/AppSecret）
- [ ] **PUBL-03**: 发布失败时能记录错误并通知运营者
- [ ] **PUBL-04**: 发布成功后能记录文章ID和发布时间
- [ ] **PUBL-05**: 系统能处理微信 API 的速率限制和错误响应

### 定时调度 (Scheduling)

- [ ] **SCHD-01**: 系统能每天早上 6:00 自动执行抓取任务
- [ ] **SCHD-02**: 抓取完成后立即自动执行 AI 处理任务
- [ ] **SCHD-03**: 任务执行失败时能发送告警通知（邮件或日志）
- [ ] **SCHD-04**: 系统能记录每次任务执行的详细日志
- [ ] **SCHD-05**: 系统重启后定时任务能自动恢复

### 数据存储 (Storage)

- [ ] **STOR-01**: 系统能将文章元数据存储在 PostgreSQL 数据库
- [ ] **STOR-02**: 系统能使用 Redis 存储已抓取文章的 URL 哈希（去重）
- [ ] **STOR-03**: 系统能记录文章的完整状态转换历史
- [ ] **STOR-04**: 数据库能支持并发访问（多个worker同时写入）

### 系统部署 (Deployment)

- [ ] **DEPL-01**: 系统能通过 Docker Compose 一键启动所有服务
- [ ] **DEPL-02**: 系统配置通过环境变量管理（.env 文件）
- [ ] **DEPL-03**: 敏感信息（API Key）不出现在代码或 Git 历史中
- [ ] **DEPL-04**: 系统能在云服务器（2核4GB）上稳定运行

## v2 Requirements

### 智能推荐

- **SMRT-01**: 系统能根据文章热度（阅读量、评论数）评分
- **SMRT-02**: 系统能将文章自动分类（AI、创业、硬件、软件等）
- **SMRT-03**: 系统能根据历史发布数据推荐相似话题文章

### 内容优化

- **OPTM-01**: 系统能为文章自动生成 SEO 优化的标题
- **OPTM-02**: 系统能 AI 推荐合适的封面图
- **OPTM-03**: 系统支持多语言翻译（不只是英译中）

### 多渠道发布

- **MULT-01**: 系统支持同时管理多个公众号
- **MULT-02**: 系统支持预约定时发布
- **MULT-03**: 系统提供草稿箱功能

### 数据分析

- **ANLY-01**: 系统能追踪已发布文章的阅读量
- **ANLY-02**: 系统能生成周度/月度内容报表
- **ANLY-03**: 系统能收集用户反馈（评论、点赞数）

### 更多新闻源

- **SRCE-01**: 支持 Ars Technica RSS
- **SRCE-02**: 支持 Wired RSS
- **SRCE-03**: 支持 VentureBeat RSS
- **SRCE-04**: 支持自定义 RSS 源配置

## Out of Scope

| Feature | Reason |
|---------|--------|
| 实时推送通知 | 定时批量处理更高效，无需实时监控 |
| 富文本编辑器 | 微信公众号后台已提供完善编辑器，无需重复开发 |
| 用户评论管理 | 专注于内容发布流程，互动管理超出范围 |
| A/B 测试 | v1 不需要，待有足够数据后考虑 |
| 付费墙/会员系统 | 公众号本身提供，不在系统范围内 |
| 多人协作审核 | v1 单人运营足够 |
| 内容日历 | v1 按日推送即可，复杂排期非必需 |
| 浏览器推送 | 仅公众号渠道 |
| 视频内容处理 | 仅文本文章，视频复杂度高 |

## Traceability

Which phases cover which requirements. Updated during roadmap creation.

| Requirement | Phase | Status |
|-------------|-------|--------|
| SCRP-01 | Phase 1 | Pending |
| SCRP-02 | Phase 1 | Pending |
| SCRP-03 | Phase 1 | Pending |
| SCRP-04 | Phase 1 | Pending |
| SCRP-05 | Phase 1 | Pending |
| SCRP-06 | Phase 1 | Pending |
| STOR-01 | Phase 1 | Pending |
| STOR-02 | Phase 1 | Pending |
| STOR-03 | Phase 1 | Pending |
| STOR-04 | Phase 1 | Pending |
| DEPL-01 | Phase 1 | Pending |
| DEPL-02 | Phase 1 | Pending |
| DEPL-03 | Phase 1 | Pending |
| DEPL-04 | Phase 1 | Pending |
| PROC-01 | Phase 2 | Pending |
| PROC-02 | Phase 2 | Pending |
| PROC-03 | Phase 2 | Pending |
| PROC-04 | Phase 2 | Pending |
| PROC-05 | Phase 2 | Pending |
| PROC-06 | Phase 2 | Pending |
| REVW-01 | Phase 3 | Pending |
| REVW-02 | Phase 3 | Pending |
| REVW-03 | Phase 3 | Pending |
| REVW-04 | Phase 3 | Pending |
| REVW-05 | Phase 3 | Pending |
| SLCT-01 | Phase 3 | Pending |
| SLCT-02 | Phase 3 | Pending |
| PUBL-01 | Phase 4 | Pending |
| PUBL-02 | Phase 4 | Pending |
| PUBL-03 | Phase 4 | Pending |
| PUBL-04 | Phase 4 | Pending |
| PUBL-05 | Phase 4 | Pending |
| SCHD-01 | Phase 5 | Pending |
| SCHD-02 | Phase 5 | Pending |
| SCHD-03 | Phase 5 | Pending |
| SCHD-04 | Phase 5 | Pending |
| SCHD-05 | Phase 5 | Pending |

**Coverage:**
- v1 requirements: 34 total
- Mapped to phases: 34
- Unmapped: 0 ✓

---
*Requirements defined: 2026-05-18*
*Last updated: 2026-05-18 after initial definition*
