# 硅谷科技新闻公众号自动化发布系统

## What This Is

一个自动化内容生产系统，每天从硅谷主流科技媒体（TechCrunch、The Verge 等）抓取 2-3 篇热门新闻，通过 AI 生成中文摘要和翻译，提供给运营者审核后一键发布到微信公众号。

## Core Value

**自动化日常内容发现和准备工作** —— 运营者无需手动浏览国外科技媒体寻找新闻，系统每天自动提供经过筛选、翻译和格式化的待发布内容，只需审核和发布。

## Requirements

### Validated

(None yet — ship to validate)

### Active

- [ ] 系统能从 TechCrunch、The Verge 等科技媒体网站抓取最新文章
- [ ] AI 自动生成文章的中文摘要和翻译
- [ ] 每天自动筛选并准备 2-3 篇待审核文章
- [ ] 提供审核界面，运营者可预览、编辑待发布内容
- [ ] 一键发布到微信公众号（通过公众号 API）
- [ ] 定时任务系统（每日自动执行）
- [ ] 文章状态管理（已抓取/已翻译/待审核/已发布）

### Out of Scope

- 实时推送 —— 定时批量处理即可，无需实时
- 多公众号支持 —— v1 只支持单个公众号
- 内容编辑器 —— 使用简单的预览和确认界面，复杂编辑在公众号后台
- 用户评论管理 —— 专注于内容发布，评论管理不在范围内
- 数据分析和报表 —— v1 只关注发布流程

## Context

### 使用场景
- 运营者已申请微信公众号，拥有 AppID 和 AppSecret
- 目标受众：关注硅谷科技动态的中文读者
- 内容来源：TechCrunch、The Verge、Ars Technica 等英文科技媒体
- 发布频率：每天 2-3 篇文章

### 工作流程
1. **自动抓取**：系统每天定时（如早上 6 点）抓取前一天的热门科技新闻
2. **AI 处理**：对每篇文章使用 AI 生成中文摘要和翻译，格式化为公众号文章
3. **智能筛选**：根据热度、话题相关性等筛选出 2-3 篇最值得发布的内容
4. **人工审核**：运营者登录审核界面，查看待发布文章，可微调或直接通过
5. **一键发布**：审核通过后，系统调用微信公众号 API 发布文章

### 技术环境
- 部署环境：云服务器（阿里云/腾讯云）
- 推荐技术栈：Python（爬虫、AI、定时任务生态成熟）
- 已有资源：微信公众号开发者权限（AppID/AppSecret）

## Constraints

- **API 限制**：微信公众号 API 有调用频率限制，需要合理控制发布频次
- **内容合规**：发布内容需符合公众号运营规范，避免敏感话题
- **翻译质量**：AI 翻译需要准确流畅，避免机翻痕迹明显
- **成本控制**：AI 处理（翻译/摘要）需控制 token 消耗，云服务器成本可控
- **稳定性**：定时任务需要稳定执行，抓取失败时有重试机制

## Key Decisions

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| 需要人工审核环节 | 确保内容质量和合规性，避免自动发布不当内容 | — Pending |
| 不特别筛选新闻主题 | 所有科技新闻都值得关注，热度优先 | — Pending |
| 每天 2-3 篇而非更多 | 保证内容质量，避免信息过载，读者更易消化 | — Pending |
| 云服务器部署 | 保证 24/7 稳定运行，不依赖个人电脑在线 | — Pending |
| Python 作为主要语言 | 爬虫（BeautifulSoup/Scrapy）和 AI（OpenAI/LangChain）生态最成熟 | — Pending |

## Evolution

This document evolves at phase transitions and milestone boundaries.

**After each phase transition** (via `/gsd-transition`):
1. Requirements invalidated? → Move to Out of Scope with reason
2. Requirements validated? → Move to Validated with phase reference
3. New requirements emerged? → Add to Active
4. Decisions to log? → Add to Key Decisions
5. "What This Is" still accurate? → Update if drifted

**After each milestone** (via `/gsd:complete-milestone`):
1. Full review of all sections
2. Core Value check — still the right priority?
3. Audit Out of Scope — reasons still valid?
4. Update Context with current state

---
*Last updated: 2026-05-18 after initialization*
