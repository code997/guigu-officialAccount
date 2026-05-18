# Phase 2: AI 内容处理 - Context

**Gathered:** 2026-05-18  
**Status:** Ready for planning

<domain>
## Phase Boundary

集成LangChain和OpenAI，将Phase 1抓取的英文文章自动翻译并格式化为适合公众号发布的中文内容。核心功能包括：生成200-300字中文摘要、英文全文翻译、专业术语处理、图片下载上传、Markdown转微信富文本格式。

**交付物：**
- LangChain处理pipeline
- OpenAI API集成模块（GPT-4o-mini）
- 图片处理服务
- 格式转换工具（Markdown → 微信富文本）
- Token成本监控日志

**这个阶段完成后：** 文章已翻译成中文并格式化，可直接用于Phase 3的审核界面展示和Phase 4的公众号发布。

</domain>

<decisions>
## Implementation Decisions

### OpenAI模型选择
- **D-01:** 使用 **GPT-4o-mini** 进行翻译和摘要生成
  - 原因：性价比高（~$0.0015/1K tokens），单篇预计成本¥1-2，远低于¥5预算
  - 翻译质量良好，满足公众号发布要求

### 成本控制策略
- **D-02:** 限制文章长度为 **5000字**（约2000 tokens）
  - 超过5000字的文章截断处理
  - 确保单篇处理成本在可控范围内

- **D-03:** 监控并记录每篇文章的token消耗和成本
  - 记录到数据库：input_tokens, output_tokens, cost
  - 成本超过阈值时记录警告日志

### Claude's Discretion

以下方面由Claude根据最佳实践决定：
- LangChain pipeline具体实现（chain类型、prompt模板）
- 专业术语识别和保留规则（AI/API/SDK等保持英文）
- 图片下载和上传到微信素材库的具体流程
- Markdown到微信富文本的转换规则
- 错误处理和重试机制
- 摘要生成的具体prompt设计（确保200-300字）

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Project Foundation
- `.planning/PROJECT.md` — 项目背景、核心价值、约束条件
- `.planning/REQUIREMENTS.md` — v1需求清单（PROC-01~06）
- `.planning/ROADMAP.md` § Phase 2 — 阶段目标、成功标准、交付物

### Research Context
- `.planning/research/STACK.md` — 推荐技术栈（LangChain 0.3.0+, OpenAI API v1.30.0+）
- `.planning/research/PITFALLS.md` — 关键风险：Token成本失控、图片链接失效

### Prior Phase Context
- `.planning/phases/01-scraping-and-storage/01-SUMMARY.md` — Phase 1交付的数据结构
- `.planning/phases/01-scraping-and-storage/01-CONTEXT.md` — Phase 1的设计决策
- `newsbot/init.sql` — articles表结构（status字段：scraped → processed）

</canonical_refs>

<code_context>
## Existing Code Insights

### Current State
Phase 1已完成基础抓取与存储：
- PostgreSQL articles表已创建，包含url, title, content, published_at等字段
- `summary`字段为NULL，等待Phase 2填充AI生成的中文摘要
- `status`字段当前为'scraped'，Phase 2处理后更新为'processed'

### Integration Points
**Phase 2读取数据：**
```sql
SELECT id, url, title, content, published_at, source 
FROM articles 
WHERE status='scraped' 
ORDER BY published_at DESC;
```

**Phase 2更新数据：**
```sql
UPDATE articles 
SET summary=?, content=?, status='processed', 
    input_tokens=?, output_tokens=?, cost=?
WHERE id=?;
```

### Reusable Assets
- Redis连接（来自Phase 1）：可用于缓存翻译结果（可选）
- PostgreSQL连接：已建立，直接复用

### Established Patterns
- 环境变量管理：所有API密钥通过.env文件配置
- Docker容器化：新服务也应通过docker-compose.yml添加
- 错误日志：使用Python logging，INFO和ERROR级别

</code_context>

<specifics>
## Specific Ideas

### OpenAI API配置
- **模型：** gpt-4o-mini
- **Temperature:** 0.3（翻译任务需要一致性，不需要创意）
- **Max tokens:** 根据任务动态调整
  - 摘要生成：~500 tokens（200-300字中文）
  - 全文翻译：~input_length * 1.5（中文通常比英文长）

### 专业术语保留规则
保持英文的术语示例：
- 技术术语：API, SDK, AI, ML, GPU, CPU, SaaS, PaaS
- 公司/产品名：OpenAI, TechCrunch, ChatGPT, GitHub
- 技术栈：Python, JavaScript, React, Docker

### 文章长度截断策略
- 检查content字段长度
- 如果 > 5000字，截取前5000字
- 在content末尾添加标记："[原文较长，已截取前5000字]"

### 成本监控字段
在articles表添加字段（Phase 2实现时）：
- input_tokens (INTEGER)
- output_tokens (INTEGER)
- cost (DECIMAL(10,4))  # 单位：人民币元
- processed_at (TIMESTAMP)

### Token成本计算
GPT-4o-mini定价（2026年）：
- Input: $0.00015 / 1K tokens
- Output: $0.0006 / 1K tokens
- 汇率：~7.2（人民币/美元）

单篇预估：
- Input: 2000 tokens (5000字) = $0.30
- Output: 1000 tokens (摘要+翻译) = $0.60
- 总计：~$0.90 ≈ ¥6.5

⚠️ 注意：实际可能超过¥5预算，需监控并优化

</specifics>

<deferred>
## Deferred Ideas

暂无 — 讨论聚焦在Phase 2范围内。

以下功能属于后续阶段：
- 人工审核和编辑界面 → Phase 3
- 公众号API发布 → Phase 4
- 定时自动执行 → Phase 5

</deferred>

---

*Phase: 02-ai-content-processing*  
*Context gathered: 2026-05-18*
