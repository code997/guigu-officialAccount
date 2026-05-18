# Phase 1: 基础抓取与存储 - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-05-18
**Phase:** 01-scraping-and-storage
**Areas discussed:** 错误处理策略

---

## 错误处理策略

### Question 1: RSS 源不可用时的处理

| Option | Description | Selected |
|--------|-------------|----------|
| 立即重试 3 次 | 指数退避（1s, 2s, 4s），快速恢复且不过度请求 | ✓ |
| 跳过失败源 | 记录错误但不重试，继续其他源 | |
| 你决定 | Claude 根据最佳实践决定 | |

**User's choice:** 立即重试 3 次（推荐）
**Notes:** 使用指数退避策略平衡可靠性和对源站的友好性

### Question 2: 重试全部失败后的处理

| Option | Description | Selected |
|--------|-------------|----------|
| 记录错误继续 | 记录到日志，继续抓取其他源，下次定时任务再试 | ✓ |
| 发送告警 | 邮件/短信通知，需要配置通知服务 | |
| 你决定 | Claude 决定如何处理 | |

**User's choice:** 记录错误继续（推荐）
**Notes:** v1 保持简单，通过日志监控即可，暂不需要告警系统

### Question 3: 速率限制的处理

| Option | Description | Selected |
|--------|-------------|----------|
| 等待后重试 | 遵守 Retry-After 头，等待指定时间后重试 | ✓ |
| 跳过此次抓取 | 记录错误，等下次定时任务 | |
| 你决定 | Claude 决定策略 | |

**User's choice:** 等待后重试（推荐）
**Notes:** 遵守 HTTP 标准，维护与源站的良好关系

### Question 4: 不完整数据的处理

| Option | Description | Selected |
|--------|-------------|----------|
| 丢弃此文章 | 记录错误，不存储不完整的数据 | ✓ |
| 部分存储 | 存储有的字段，标记为不完整 | |
| 你决定 | Claude 决定如何处理 | |

**User's choice:** 丢弃此文章（推荐）
**Notes:** 保证数据质量，不完整的文章无法用于后续 AI 处理和发布

---

## Claude's Discretion

以下方面用户授权 Claude 根据最佳实践决定：
- 数据库 schema 具体设计（字段类型、索引、约束）
- Redis 去重 key 的命名和过期策略
- Docker Compose 服务编排细节
- Scrapy 爬虫的具体配置（并发数、下载延迟等）
- 日志格式和级别
- 测试策略
- 数据保留期限（用户未选择讨论此主题）
- 监控和日志详细程度（用户未选择讨论此主题）
- 开发测试流程（用户未选择讨论此主题）

## Deferred Ideas

无 — 讨论保持在 Phase 1 范围内，未提出超出当前阶段的想法。
