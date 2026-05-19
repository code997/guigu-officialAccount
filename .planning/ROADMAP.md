# Roadmap: 硅谷科技新闻公众号自动化发布系统

**Created:** 2026-05-18  
**Project Mode:** Vertical MVP  
**Granularity:** Coarse (3-5 phases, 1-3 plans each)

## Overview

5 个阶段，从手动抓取到全自动化，每个阶段都交付可用的端到端功能。

| Phase | Name | Requirements | Goal |
|-------|------|--------------|------|
| 1 | 基础抓取与存储 | SCRP-01~06, STOR-01~04, DEPL-01~04 | 能手动触发抓取并存储文章 |
| 2 | AI 内容处理 | PROC-01~06 | 能将抓取的文章翻译成中文并格式化 |
| 3 | 审核与管理界面 | REVW-01~05, SLCT-01~02 | 运营者能通过界面查看和管理待发布内容 |
| 4 | 公众号发布集成 | PUBL-01~05 | 能一键发布审核通过的文章到公众号 |
| 5 | 自动化与监控 | SCHD-01~05 | 全流程自动化，每日自动执行 |

---

## Phase 1: 基础抓取与存储

**Goal:** 建立可靠的内容抓取和存储系统，能手动触发抓取并将文章存入数据库。

**Mode:** mvp

**Success Criteria:**
1. ✓ 成功抓取 TechCrunch 和 The Verge 的 RSS 订阅
2. ✓ 文章数据（标题、正文、图片、时间）完整存储到 PostgreSQL
3. ✓ URL 去重功能正常（重复文章不会再次存储）
4. ✓ 通过 Docker Compose 一键启动所有服务
5. ✓ 手动运行 scraper 脚本能成功抓取 10+ 篇文章

**Requirements Covered:**
- SCRP-01: 抓取 TechCrunch RSS
- SCRP-02: 抓取 The Verge RSS
- SCRP-03: 解析文章内容
- SCRP-04: URL 去重
- SCRP-05: 遵守 robots.txt 和速率限制
- SCRP-06: 失败重试机制
- STOR-01: PostgreSQL 存储
- STOR-02: Redis 去重
- STOR-03: 状态历史记录
- STOR-04: 并发访问支持
- DEPL-01: Docker Compose 部署
- DEPL-02: 环境变量配置
- DEPL-03: 密钥安全管理
- DEPL-04: 云服务器运行

**Deliverables:**
- 数据库 schema 设计（articles 表）
- Scrapy 爬虫项目（2 个 spider）
- Docker Compose 配置
- .env.example 模板
- README 部署文档

**Why This First:**
基础数据流是整个系统的根基。没有稳定的抓取，后续所有功能都无法进行。

---

## Phase 2: AI 内容处理

**Goal:** 集成 LangChain 和 OpenAI，将抓取的英文文章自动翻译并格式化为适合公众号发布的中文内容。

**Success Criteria:**
1. ✓ AI 生成的摘要准确且在 200-300 字范围内
2. ✓ 翻译质量流畅，专业术语处理正确（AI/API/SDK 保持英文）
3. ✓ 图片成功下载并上传到微信素材库
4. ✓ Markdown 正确转换为微信富文本格式
5. ✓ Token 消耗被记录，单篇文章处理成本 < ¥5

**Requirements Covered:**
- PROC-01: AI 生成中文摘要
- PROC-02: 英文翻译成中文
- PROC-03: 专业术语正确处理
- PROC-04: 图片下载和上传
- PROC-05: 格式转换
- PROC-06: Token 成本监控

**Deliverables:**
- LangChain 处理 pipeline
- OpenAI API 集成模块
- 图片处理服务
- 格式转换工具
- 成本监控日志

**Why This Second:**
有了原始数据后，AI 处理是价值链的核心环节。这一步完成后，内容已经可以用于发布。

---

## Phase 3: 审核与管理界面

**Goal:** 提供 Web 界面让运营者能查看、预览和管理待发布的文章。

**Mode:** mvp

**Plans:** 4 plans

Plans:
- [x] 03-01-PLAN.md — 用户认证系统（登录功能）— ✓ Completed (3/3 tasks, 24 min)
- [x] 03-02-PLAN.md — 文章列表展示（待审核视图）— ✓ Completed
- [x] 03-03-PLAN.md — 文章预览功能 — ✓ Completed (待人工验证)
- [ ] 03-04-PLAN.md — 文章操作和历史记录

**Success Criteria:**
1. ✓ 界面能展示所有待审核文章列表（标题、摘要、状态）
2. ✓ 点击文章能预览完整的格式化内容（与公众号效果一致）
3. ✓ 能对文章执行"发布"和"拒绝"操作
4. ✓ 能查看历史发布记录（已发布/已拒绝）
5. ✓ 界面响应时间 < 1 秒

**Requirements Covered:**
- REVW-01: Web 界面展示列表
- REVW-02: 预览功能
- REVW-03: 发布/拒绝操作
- REVW-04: 状态显示
- REVW-05: 历史记录查看
- SLCT-01: 每日筛选 2-3 篇
- SLCT-02: 筛选标准（时间+质量）

**Deliverables:**
- FastAPI 后端 API
- Vite + React + Material-UI 前端界面
- 文章预览组件
- 状态管理接口
- JWT 认证系统

**Why This Third:**
审核界面让运营者能介入流程，确保发布内容的质量和合规性。这是"人在环路"的关键环节。


---

## Phase 4: 公众号发布集成

**Goal:** 集成微信公众号 API，实现一键发布审核通过的文章。

**Mode:** mvp

**Success Criteria:**
1. ✓ 成功配置公众号 API 凭证（AppID/AppSecret）
2. ✓ 测试文章成功发布到公众号
3. ✓ 发布失败时能记录详细错误信息
4. ✓ 发布成功后能在界面看到文章链接
5. ✓ 处理微信 API 速率限制（429 错误自动重试）

**Requirements Covered:**
- PUBL-01: 通过公众号 API 发布
- PUBL-02: API 凭证验证
- PUBL-03: 错误记录和通知
- PUBL-04: 记录文章ID和时间
- PUBL-05: 速率限制处理

**Deliverables:**
- wechatpy SDK 集成
- 发布服务模块
- API 错误处理
- 发布状态追踪

**Why This Fourth:**
有了内容和审核流程后，发布到公众号是最终交付价值的环节。这一步完成后，系统已经可以手动端到端使用。

---

## Phase 5: 自动化与监控

**Goal:** 实现全流程自动化，每天自动抓取、处理、筛选，并提供监控告警。

**Mode:** mvp

**Success Criteria:**
1. ✓ 每天早上 6:00 自动执行抓取任务
2. ✓ 抓取完成后自动触发 AI 处理
3. ✓ 筛选出 2-3 篇文章进入待审核状态
4. ✓ 任务失败时发送告警（邮件或日志）
5. ✓ 连续 7 天稳定运行，无人工干预

**Requirements Covered:**
- SCHD-01: 每日早上 6:00 定时抓取
- SCHD-02: 自动触发 AI 处理
- SCHD-03: 失败告警通知
- SCHD-04: 详细日志记录
- SCHD-05: 重启后自动恢复

**Deliverables:**
- Celery Beat 定时任务配置
- 任务编排脚本
- 失败告警服务
- 健康检查脚本
- 运维文档

**Why This Last:**
自动化是锦上添花。前面 4 个阶段已经实现了完整的手动流程，现在把人工触发的部分改为定时自动执行。

---

## Requirement Coverage Analysis

### Mapped Requirements (34/34 = 100%)

**Phase 1 (14 requirements):**
SCRP-01, SCRP-02, SCRP-03, SCRP-04, SCRP-05, SCRP-06, STOR-01, STOR-02, STOR-03, STOR-04, DEPL-01, DEPL-02, DEPL-03, DEPL-04

**Phase 2 (6 requirements):**
PROC-01, PROC-02, PROC-03, PROC-04, PROC-05, PROC-06

**Phase 3 (7 requirements):**
REVW-01, REVW-02, REVW-03, REVW-04, REVW-05, SLCT-01, SLCT-02

**Phase 4 (5 requirements):**
PUBL-01, PUBL-02, PUBL-03, PUBL-04, PUBL-05

**Phase 5 (5 requirements):**
SCHD-01, SCHD-02, SCHD-03, SCHD-04, SCHD-05

### Unmapped Requirements
None ✓ — All v1 requirements are covered

---

## Phase Dependencies

```
Phase 1 (基础抓取与存储)
  ↓
Phase 2 (AI 内容处理) — 依赖 Phase 1 的数据存储
  ↓
Phase 3 (审核与管理界面) — 依赖 Phase 2 的处理结果
  ↓
Phase 4 (公众号发布集成) — 依赖 Phase 3 的审核流程
  ↓
Phase 5 (自动化与监控) — 依赖 Phase 1-4 的所有功能
```

**关键路径:** Phase 1 → 2 → 3 → 4 → 5（串行依赖）

---

## Estimated Timeline

| Phase | Estimated Duration | Key Risk |
|-------|-------------------|----------|
| Phase 1 | 1 周 | Scrapy 配置和 Docker 部署 |
| Phase 2 | 1 周 | OpenAI API token 成本控制 |
| Phase 3 | 1 周 | 前端界面开发 |
| Phase 4 | 1 周 | 微信 API 调试和错误处理 |
| Phase 5 | 1 周 | Celery 定时任务稳定性 |

**Total:** 5 周（如果顺利）

---

## Success Metrics

**Phase-Level:**
- 每个 Phase 的 Success Criteria 全部达成 ✓

**System-Level (v1 完成标准):**
- ✓ 每日自动抓取 10-20 篇文章
- ✓ AI 处理生成 2-3 篇待审核文章
- ✓ 审核界面流畅（< 1s 响应）
- ✓ 发布成功率 > 95%
- ✓ 平均处理时间 < 5 分钟/篇
- ✓ OpenAI API 成本 < ¥50/天
- ✓ 系统连续稳定运行 7 天无故障

---

*Roadmap created: 2026-05-18*
*Last updated: 2026-05-18*
