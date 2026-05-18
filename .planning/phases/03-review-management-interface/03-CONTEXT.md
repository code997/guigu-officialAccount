# Phase 3: 审核与管理界面 - Context

**Gathered:** 2026-05-18  
**Status:** Ready for planning

<domain>
## Phase Boundary

构建 Web 界面，让运营者能查看、预览和管理待发布的已翻译文章。核心功能包括：展示待审核文章列表、预览完整格式化内容、执行发布/拒绝操作、查看历史记录、简单规则筛选推荐文章。

**交付物：**
- Vite + React 前端应用
- FastAPI 后端 API
- 文章列表和预览界面
- 简单密码认证
- 筛选推荐逻辑

**这个阶段完成后：** 运营者能通过 Web 界面管理已翻译的文章，选择发布或拒绝，为 Phase 4 的公众号发布集成做好准备。

</domain>

<decisions>
## Implementation Decisions

### 前端技术栈
- **D-01:** 使用 **Vite + React** 构建单页应用
  - 原因：现代化工具链，启动快、打包快、配置简单
  - Vite 4.x + React 18.x
  
- **D-02:** 使用 **Material-UI (MUI)** 作为 UI 组件库
  - 原因：专业的 UI 库，组件丰富（Table, Card, Dialog, Tabs），适合管理后台
  - MUI v5，支持主题定制
  
- **D-03:** 使用 **React Query + Context API** 管理状态
  - React Query：处理服务端数据获取、缓存、同步
  - Context API：处理全局 UI 状态（认证、主题等）
  - 不使用 Redux，避免过度复杂

### 界面布局设计
- **D-04:** 文章列表采用 **卡片 (Card) 布局**
  - 每张卡片显示：标题、中文摘要、来源、发布时间、状态徽章
  - 卡片底部有"预览"和"操作"按钮（发布/拒绝）
  - 响应式网格布局（桌面 3列，平板 2列，手机 1列）
  
- **D-05:** 文章预览采用 **新页面 (Route)** 方式
  - 点击"预览"后跳转到 `/articles/:id` 路由
  - 预览页面全屏显示格式化的文章内容（模拟公众号样式）
  - 顶部有返回按钮和操作按钮
  
- **D-06:** 导航结构：**顶部导航栏 + Tab 切换**
  - 顶部固定导航栏：Logo + 标题
  - 下方使用 MUI Tabs 切换视图：
    - "待审核" Tab：显示 status='processed' 的文章
    - "历史记录" Tab：显示 status='published' 或 'rejected' 的文章
  - 简洁明了，适合两个主要功能

### 响应式设计
- **D-07:** 界面必须 **完全适配移动端**
  - 响应式断点：
    - 桌面端（≥1024px）：3 列卡片网格
    - 平板端（768-1023px）：2 列卡片网格
    - 移动端（<768px）：1 列卡片网格，全宽布局
  - 移动端优化：
    - 卡片内容精简，只显示核心信息（标题、摘要前 100 字）
    - 按钮尺寸增大，适合触摸操作（最小 44x44px）
    - 导航栏在移动端自适应收缩
    - 预览页面支持手势滑动返回
  - 使用 MUI 的 responsive utilities 和 Grid/Stack 组件
  - 移动端优先设计原则（Mobile First）

### 筛选推荐逻辑
- **D-08:** 使用 **简单规则筛选** 实现 SLCT-01/SLCT-02
  - 筛选条件：
    1. 发布时间在 24 小时内
    2. 文章字数 500-3000 字（英文 word count）
    3. 按发布时间倒序排列
  - 界面上对符合条件的文章显示"推荐"徽章
  - 最终由人工在界面上选择 2-3 篇发布
  - 不使用 AI 评分（避免增加 token 成本）

### 用户认证方案
- **D-09:** 实现 **简单密码认证**
  - 首次访问或 session 过期时要求输入密码
  - 密码存储在环境变量 `ADMIN_PASSWORD`（.env 文件）
  - 后端生成 JWT token，存储在浏览器 localStorage
  - Token 有效期 7 天
  - 不支持多用户，单一管理员密码

### 后端 API 设计
- **D-10:** 使用 **FastAPI** 构建 RESTful API
  - 路由结构：
    - `POST /api/auth/login` - 密码认证，返回 JWT
    - `GET /api/articles` - 获取文章列表（支持筛选参数）
    - `GET /api/articles/:id` - 获取单篇文章详情
    - `PUT /api/articles/:id/status` - 更新文章状态（发布/拒绝）
    - `GET /api/articles/recommended` - 获取推荐文章（应用筛选规则）
  - 数据格式：JSON
  - 错误处理：标准 HTTP 状态码 + 错误消息

### Claude's Discretion

以下方面由 Claude 根据最佳实践决定：
- React 组件的具体文件组织和命名
- MUI 主题配置和样式定制
- React Query 的查询 key 命名和缓存策略
- 具体的表单验证规则
- 加载状态和错误提示的 UI 实现
- FastAPI 的中间件配置（CORS、日志等）
- JWT token 的具体加密方式和过期处理
- 数据库查询的性能优化（索引、分页）

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Project Foundation
- `.planning/PROJECT.md` — 项目背景、核心价值、约束条件
- `.planning/REQUIREMENTS.md` — v1 需求清单（REVW-01~05, SLCT-01~02）
- `.planning/ROADMAP.md` § Phase 3 — 阶段目标、成功标准、交付物

### Prior Phase Context
- `.planning/phases/01-scraping-and-storage/01-SUMMARY.md` — Phase 1 交付的数据库 schema
- `.planning/phases/02-ai-content-processing/02-SUMMARY.md` — Phase 2 交付的处理结果格式
- `newsbot/init.sql` — articles 表结构，status 字段流转

### Technical References
- Material-UI 官方文档: https://mui.com/material-ui/getting-started/
- React Query 官方文档: https://tanstack.com/query/latest
- FastAPI 官方文档: https://fastapi.tiangolo.com/

</canonical_refs>

<code_context>
## Existing Code Insights

### Current State
- Phase 1 完成：PostgreSQL articles 表已建立
- Phase 2 完成：文章已翻译，summary 和 translated_content 字段已填充
- Docker Compose 已配置 postgres 和 redis 服务

### Database Schema
从 `newsbot/init.sql` 得知 articles 表结构：
```sql
-- 关键字段：
id (SERIAL PRIMARY KEY)
url (TEXT, 文章原链接)
source (VARCHAR(50), 来源：'techcrunch' 或 'theverge')
title (TEXT, 原文标题)
summary (TEXT, AI 生成的中文摘要, Phase 2 填充)
translated_content (TEXT, 翻译后的中文全文, Phase 2 填充)
published_at (TIMESTAMP, 原文发布时间)
status (VARCHAR(20), 状态流转)
  - 'scraped' (Phase 1)
  - 'processed' (Phase 2)
  - 'pending_review' (Phase 3 待审核)
  - 'published' (Phase 3 已发布)
  - 'rejected' (Phase 3 已拒绝)
```

### Integration Points
**Phase 3 读取数据：**
```sql
-- 待审核列表
SELECT * FROM articles WHERE status='processed' ORDER BY published_at DESC;

-- 推荐文章（24小时内）
SELECT * FROM articles 
WHERE status='processed' 
  AND published_at > NOW() - INTERVAL '24 hours'
ORDER BY published_at DESC;
```

**Phase 3 更新数据：**
```sql
-- 标记为待审核
UPDATE articles SET status='pending_review' WHERE id=?;

-- 发布
UPDATE articles SET status='published' WHERE id=?;

-- 拒绝
UPDATE articles SET status='rejected' WHERE id=?;
```

### Docker Integration
Phase 3 需要添加两个新服务：
- **frontend** - React 应用（Vite dev server 或 nginx）
- **backend** - FastAPI 服务

复用现有的 postgres 和 redis 服务。

### Established Patterns
- 环境变量管理：所有配置通过 .env 文件
- Docker 容器化：新服务通过 docker-compose.yml 添加
- 错误日志：使用 Python logging（backend）和 console.error（frontend）

</code_context>

<specifics>
## Specific Ideas

### React 应用结构
```
frontend/
├── src/
│   ├── components/
│   │   ├── ArticleCard.tsx       # 文章卡片组件
│   │   ├── ArticleList.tsx       # 文章列表容器
│   │   ├── ArticlePreview.tsx    # 文章预览页面
│   │   ├── LoginForm.tsx         # 登录表单
│   │   └── NavigationBar.tsx     # 顶部导航栏
│   ├── pages/
│   │   ├── HomePage.tsx          # 主页（待审核/历史记录 Tabs）
│   │   ├── PreviewPage.tsx       # 预览详情页
│   │   └── LoginPage.tsx         # 登录页
│   ├── api/
│   │   └── articles.ts           # React Query hooks
│   ├── contexts/
│   │   └── AuthContext.tsx       # 认证状态 Context
│   ├── App.tsx
│   └── main.tsx
├── package.json
├── vite.config.ts
└── Dockerfile
```

### FastAPI 应用结构
```
backend/
├── app/
│   ├── main.py                   # FastAPI 应用入口
│   ├── routers/
│   │   ├── auth.py               # 认证路由
│   │   └── articles.py           # 文章路由
│   ├── models/
│   │   └── article.py            # Pydantic 模型
│   ├── services/
│   │   ├── auth_service.py       # JWT 生成和验证
│   │   ├── article_service.py    # 文章查询逻辑
│   │   └── filter_service.py     # 筛选推荐逻辑
│   ├── database.py               # PostgreSQL 连接
│   └── config.py                 # 环境变量配置
├── requirements.txt
└── Dockerfile
```

### 筛选推荐算法（伪代码）
```python
def get_recommended_articles():
    """获取推荐文章：24小时内 + 500-3000字"""
    now = datetime.now()
    yesterday = now - timedelta(days=1)
    
    articles = session.query(Article).filter(
        Article.status == 'processed',
        Article.published_at >= yesterday,
        Article.content.length() >= 500,
        Article.content.length() <= 3000
    ).order_by(Article.published_at.desc()).all()
    
    return articles
```

### MUI 主题配置
```typescript
const theme = createTheme({
  palette: {
    primary: {
      main: '#1976d2', // 蓝色主题
    },
    success: {
      main: '#4caf50', // 绿色（发布）
    },
    error: {
      main: '#f44336', // 红色（拒绝）
    },
  },
  typography: {
    fontFamily: '"Roboto", "Noto Sans SC", sans-serif',
  },
  breakpoints: {
    values: {
      xs: 0,
      sm: 600,
      md: 768,
      lg: 1024,
      xl: 1536,
    },
  },
});
```

### 移动端响应式实现
```typescript
// 响应式卡片网格
<Grid container spacing={2}>
  <Grid item xs={12} md={6} lg={4}>
    <ArticleCard article={article} />
  </Grid>
</Grid>

// 移动端适配的卡片组件
const ArticleCard = ({ article }) => {
  const theme = useTheme();
  const isMobile = useMediaQuery(theme.breakpoints.down('md'));
  
  return (
    <Card>
      <CardContent>
        <Typography variant="h6" noWrap={isMobile}>
          {article.title}
        </Typography>
        <Typography variant="body2" color="text.secondary">
          {isMobile 
            ? article.summary.substring(0, 100) + '...'  // 移动端只显示前100字
            : article.summary.substring(0, 200) + '...'
          }
        </Typography>
      </CardContent>
      <CardActions>
        {/* 移动端按钮尺寸加大 */}
        <Button 
          size={isMobile ? "large" : "medium"}
          sx={{ minHeight: isMobile ? 44 : 36 }}
        >
          预览
        </Button>
      </CardActions>
    </Card>
  );
};

// 移动端导航栏自适应
<AppBar position="sticky">
  <Toolbar>
    <Typography variant={isMobile ? "h6" : "h5"}>
      文章审核系统
    </Typography>
  </Toolbar>
</AppBar>
```

### JWT 认证流程
1. 用户输入密码 → POST /api/auth/login
2. 后端验证密码与 ADMIN_PASSWORD 是否匹配
3. 匹配成功：生成 JWT token（有效期 7 天）
4. 前端将 token 存储到 localStorage
5. 后续请求在 Authorization header 中携带 token
6. 后端中间件验证 token 有效性

### 环境变量配置
新增环境变量（.env.example）：
```
# Phase 3: Review Management Interface
ADMIN_PASSWORD=your_admin_password_here
JWT_SECRET_KEY=your_jwt_secret_key_here
JWT_EXPIRATION_DAYS=7
FRONTEND_PORT=3000
BACKEND_PORT=8000
```

</specifics>

<deferred>
## Deferred Ideas

暂无 — 讨论聚焦在 Phase 3 范围内。

以下功能属于后续阶段：
- 公众号API发布功能 → Phase 4
- 定时自动执行调度 → Phase 5
- 多用户权限管理 → v2
- A/B 测试和数据分析 → v2
- 富文本编辑器 → 超出范围（微信后台已提供）

</deferred>

---

*Phase: 03-review-management-interface*  
*Context gathered: 2026-05-18*
