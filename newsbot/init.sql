-- 初始化数据库schema for 硅谷科技新闻公众号自动化发布系统
-- Phase 1: 基础抓取与存储

-- Articles表：存储抓取的文章
CREATE TABLE IF NOT EXISTS articles (
    id SERIAL PRIMARY KEY,
    url TEXT NOT NULL UNIQUE,              -- 原文链接（唯一索引，用于去重）
    url_hash VARCHAR(32) NOT NULL UNIQUE,  -- URL的MD5哈希（Redis去重用）
    source VARCHAR(50) NOT NULL,           -- 来源：'techcrunch'或'theverge'
    title TEXT NOT NULL,                   -- 文章标题
    content TEXT NOT NULL,                 -- 完整正文
    summary TEXT,                          -- AI生成的中文摘要（Phase 2填充）
    image_url TEXT,                        -- 图片URL（可选）
    published_at TIMESTAMP NOT NULL,       -- 原文发布时间
    scraped_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,  -- 抓取时间
    status VARCHAR(20) DEFAULT 'scraped',  -- 状态：scraped→processed→pending_review→published
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 索引：优化查询性能
CREATE INDEX IF NOT EXISTS idx_articles_status ON articles(status);
CREATE INDEX IF NOT EXISTS idx_articles_published_at ON articles(published_at DESC);
CREATE INDEX IF NOT EXISTS idx_articles_source ON articles(source);

-- 触发器：自动更新updated_at字段
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER update_articles_updated_at
    BEFORE UPDATE ON articles
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- Phase 2: AI处理相关字段
ALTER TABLE articles ADD COLUMN IF NOT EXISTS translated_content TEXT;  -- 翻译后的中文全文
ALTER TABLE articles ADD COLUMN IF NOT EXISTS input_tokens INTEGER;  -- 输入token数
ALTER TABLE articles ADD COLUMN IF NOT EXISTS output_tokens INTEGER;  -- 输出token数
ALTER TABLE articles ADD COLUMN IF NOT EXISTS processing_cost DECIMAL(10,4);  -- 处理成本（元）
ALTER TABLE articles ADD COLUMN IF NOT EXISTS processed_at TIMESTAMP;  -- 处理完成时间

-- 索引：优化AI处理相关查询
CREATE INDEX IF NOT EXISTS idx_articles_processed_at ON articles(processed_at DESC);

-- Phase 4: 微信公众号发布
ALTER TABLE articles ADD COLUMN IF NOT EXISTS wechat_media_id TEXT;
ALTER TABLE articles ADD COLUMN IF NOT EXISTS wechat_article_url TEXT;
ALTER TABLE articles ADD COLUMN IF NOT EXISTS original_title TEXT;

-- 验证查询
-- SELECT COUNT(*) FROM articles;
-- SELECT source, COUNT(*) FROM articles GROUP BY source;
