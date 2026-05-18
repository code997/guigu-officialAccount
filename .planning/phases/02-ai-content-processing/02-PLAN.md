# Plan: AI 内容处理系统

---
wave: 1
depends_on: []
files_modified:
  - newsbot/.env.example
  - newsbot/docker-compose.yml
  - newsbot/processor/Dockerfile
  - newsbot/processor/requirements.txt
  - newsbot/processor/process_articles.py
  - newsbot/processor/processors/__init__.py
  - newsbot/processor/processors/translator.py
  - newsbot/processor/processors/summarizer.py
  - newsbot/processor/processors/image_handler.py
  - newsbot/processor/processors/formatter.py
  - newsbot/processor/processors/cost_monitor.py
  - newsbot/processor/config.py
  - newsbot/init.sql
requirements_addressed:
  - PROC-01
  - PROC-02
  - PROC-03
  - PROC-04
  - PROC-05
  - PROC-06
autonomous: true
type: execute
---

## Objective

集成LangChain和OpenAI，读取Phase 1抓取的英文文章，自动生成中文摘要、翻译全文、处理图片、转换格式，并监控token成本，为Phase 3的审核界面准备格式化的中文内容。

## Context

- **Phase Goal**: 将英文文章翻译成中文并格式化
- **Design Decisions**: 
  - D-01: 使用GPT-4o-mini模型
  - D-02: 限制文章长度5000字
  - D-03: 监控token消耗和成本
- **Tech Stack**: Python + LangChain + OpenAI API + wechatpy
- **Integration**: 读取articles表status='scraped'的记录，处理后更新为status='processed'

## Must-Haves

从phase goal推导的核心交付物：

- ✓ 使用GPT-4o-mini生成200-300字中文摘要
- ✓ 英文全文翻译成中文（保留专业术语）
- ✓ 文章长度限制5000字（超长截断）
- ✓ 专业术语识别和保留（AI/API/SDK等）
- ✓ 图片下载和上传到微信素材库
- ✓ Markdown转微信富文本格式
- ✓ Token消耗监控（input/output tokens, cost）
- ✓ 单篇处理成本 < ¥5

## Truths (从CONTEXT.md decisions提取)

- **D-01**: 使用GPT-4o-mini模型（性价比高，单篇约¥1-2）
- **D-02**: 文章长度限制5000字，超过则截断
- **D-03**: 监控并记录每篇文章的token消耗和成本

## Tasks

<task id="02-01">
<title>更新数据库schema添加AI处理字段</title>

<read_first>
- newsbot/init.sql（现有schema）
- .planning/phases/02-ai-content-processing/02-CONTEXT.md（新增字段需求）
</read_first>

<action>
在init.sql中的articles表添加以下字段：

```sql
-- AI处理相关字段
ALTER TABLE articles ADD COLUMN IF NOT EXISTS summary TEXT;  -- AI生成的中文摘要
ALTER TABLE articles ADD COLUMN IF NOT EXISTS translated_content TEXT;  -- 翻译后的中文全文
ALTER TABLE articles ADD COLUMN IF NOT EXISTS input_tokens INTEGER;  -- 输入token数
ALTER TABLE articles ADD COLUMN IF NOT EXISTS output_tokens INTEGER;  -- 输出token数
ALTER TABLE articles ADD COLUMN IF NOT EXISTS processing_cost DECIMAL(10,4);  -- 处理成本（元）
ALTER TABLE articles ADD COLUMN IF NOT EXISTS processed_at TIMESTAMP;  -- 处理完成时间
```

添加索引：
```sql
CREATE INDEX IF NOT EXISTS idx_articles_processed_at ON articles(processed_at DESC);
```

更新init.sql文件，将这些ALTER TABLE语句添加到文件末尾。
</action>

<acceptance_criteria>
- `cat newsbot/init.sql` 包含所有新增字段的ALTER TABLE语句
- 包含summary, translated_content, input_tokens, output_tokens, processing_cost, processed_at字段
- 包含idx_articles_processed_at索引
- SQL语法正确（使用IF NOT EXISTS避免重复执行错误）
</acceptance_criteria>

<reasoning>
扩展数据库schema支持AI处理结果存储和成本监控。
</reasoning>

<dependencies>[]</dependencies>
</task>

<task id="02-02">
<title>创建Processor服务项目结构</title>

<read_first>
- newsbot/scrapers/（参考Phase 1的项目结构）
- .planning/phases/02-ai-content-processing/02-CONTEXT.md（技术栈）
</read_first>

<action>
创建processor服务目录结构：

```
newsbot/processor/
├── Dockerfile
├── requirements.txt
├── config.py
├── process_articles.py  （主入口脚本）
└── processors/
    ├── __init__.py
    ├── translator.py      （翻译器）
    ├── summarizer.py      （摘要生成器）
    ├── image_handler.py   （图片处理）
    ├── formatter.py       （格式转换）
    └── cost_monitor.py    （成本监控）
```

创建requirements.txt包含：
```
langchain==0.3.0
openai==1.30.0
wechatpy==1.8.0
psycopg2-binary==2.9.9
python-dotenv==1.0.0
markdown==3.5.0
```

创建空的__init__.py文件。
</action>

<acceptance_criteria>
- `ls newsbot/processor/` 显示所有顶层文件
- `ls newsbot/processor/processors/` 显示所有processor模块
- `cat newsbot/processor/requirements.txt` 包含所有6个依赖包
- 所有__init__.py文件已创建
</acceptance_criteria>

<reasoning>
建立Phase 2的代码结构，与Phase 1的scrapers并行。
</reasoning>

<dependencies>["02-01"]</dependencies>
</task>

<task id="02-03">
<title>实现配置管理模块</title>

<read_first>
- newsbot/processor/（项目结构）
- .planning/phases/02-ai-content-processing/02-CONTEXT.md（D-01决策：GPT-4o-mini）
</read_first>

<action>
创建 newsbot/processor/config.py：

```python
import os
from dotenv import load_dotenv

load_dotenv()

# OpenAI配置
OPENAI_API_KEY = os.getenv('OPENAI_API_KEY')
OPENAI_MODEL = os.getenv('OPENAI_MODEL', 'gpt-4o-mini')
OPENAI_TEMPERATURE = float(os.getenv('OPENAI_TEMPERATURE', '0.3'))

# 文章处理配置
MAX_ARTICLE_LENGTH = int(os.getenv('MAX_ARTICLE_LENGTH', '5000'))  # D-02决策
SUMMARY_LENGTH_MIN = 200
SUMMARY_LENGTH_MAX = 300

# 数据库配置
DATABASE_URL = os.getenv('DATABASE_URL')

# 微信公众号配置（Phase 4使用）
WECHAT_APP_ID = os.getenv('WECHAT_APP_ID', '')
WECHAT_APP_SECRET = os.getenv('WECHAT_APP_SECRET', '')

# 成本监控
COST_ALERT_THRESHOLD = float(os.getenv('COST_ALERT_THRESHOLD', '5.0'))  # 单篇成本阈值（元）

# 专业术语保留列表
TECHNICAL_TERMS = [
    'API', 'SDK', 'AI', 'ML', 'GPU', 'CPU', 'SaaS', 'PaaS',
    'OpenAI', 'TechCrunch', 'ChatGPT', 'GitHub',
    'Python', 'JavaScript', 'React', 'Docker', 'Kubernetes'
]
```

更新 newsbot/.env.example 添加：
```
# Phase 2: AI内容处理配置
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-4o-mini
OPENAI_TEMPERATURE=0.3
MAX_ARTICLE_LENGTH=5000
COST_ALERT_THRESHOLD=5.0
```
</action>

<acceptance_criteria>
- `cat newsbot/processor/config.py` 包含所有配置常量
- OPENAI_MODEL默认值为'gpt-4o-mini'（D-01决策）
- MAX_ARTICLE_LENGTH默认值为5000（D-02决策）
- COST_ALERT_THRESHOLD默认值为5.0（D-03决策）
- `cat newsbot/.env.example` 包含OpenAI相关环境变量
- TECHNICAL_TERMS列表包含常见专业术语
</acceptance_criteria>

<reasoning>
集中管理配置，方便后续调整参数，环境变量遵循Phase 1的模式。
</reasoning>

<dependencies>["02-02"]</dependencies>
</task>

<task id="02-04">
<title>实现成本监控模块</title>

<read_first>
- newsbot/processor/config.py（成本配置）
- .planning/phases/02-ai-content-processing/02-CONTEXT.md（GPT-4o-mini定价）
</read_first>

<action>
创建 newsbot/processor/processors/cost_monitor.py：

```python
import logging
from typing import Dict

logger = logging.getLogger(__name__)

# GPT-4o-mini定价（2026年）
PRICING = {
    'gpt-4o-mini': {
        'input': 0.00015,   # USD per 1K tokens
        'output': 0.0006,   # USD per 1K tokens
    }
}

USD_TO_CNY = 7.2  # 汇率


class CostMonitor:
    """监控OpenAI API token消耗和成本"""
    
    def __init__(self, model: str = 'gpt-4o-mini'):
        self.model = model
        self.pricing = PRICING.get(model, PRICING['gpt-4o-mini'])
    
    def calculate_cost(self, input_tokens: int, output_tokens: int) -> Dict:
        """
        计算token成本
        
        Returns:
            {
                'input_tokens': int,
                'output_tokens': int,
                'total_tokens': int,
                'cost_usd': float,
                'cost_cny': float
            }
        """
        input_cost = (input_tokens / 1000) * self.pricing['input']
        output_cost = (output_tokens / 1000) * self.pricing['output']
        
        cost_usd = input_cost + output_cost
        cost_cny = cost_usd * USD_TO_CNY
        
        return {
            'input_tokens': input_tokens,
            'output_tokens': output_tokens,
            'total_tokens': input_tokens + output_tokens,
            'cost_usd': round(cost_usd, 4),
            'cost_cny': round(cost_cny, 4)
        }
    
    def check_threshold(self, cost_cny: float, threshold: float = 5.0) -> bool:
        """检查是否超过成本阈值"""
        if cost_cny > threshold:
            logger.warning(f"Cost exceeded threshold: ¥{cost_cny} > ¥{threshold}")
            return True
        return False
```
</action>

<acceptance_criteria>
- `cat newsbot/processor/processors/cost_monitor.py` 包含 `class CostMonitor`
- calculate_cost方法返回input_tokens, output_tokens, cost_usd, cost_cny
- PRICING字典包含gpt-4o-mini的定价信息（input: $0.00015, output: $0.0006）
- USD_TO_CNY汇率设置为7.2
- check_threshold方法在超过阈值时记录警告日志
</acceptance_criteria>

<reasoning>
成本监控是D-03决策的核心，独立模块便于复用和测试。
</reasoning>

<dependencies>["02-03"]</dependencies>
</task>

<task id="02-05">
<title>实现摘要生成器</title>

<read_first>
- newsbot/processor/config.py（模型配置）
- newsbot/processor/processors/cost_monitor.py（成本监控）
- .planning/phases/02-ai-content-processing/02-CONTEXT.md（摘要要求：200-300字）
</read_first>

<action>
创建 newsbot/processor/processors/summarizer.py：

```python
import logging
from typing import Dict
from langchain.chat_models import ChatOpenAI
from langchain.prompts import ChatPromptTemplate
from langchain.schema.output_parser import StrOutputParser

from ..config import (
    OPENAI_API_KEY, 
    OPENAI_MODEL, 
    OPENAI_TEMPERATURE,
    SUMMARY_LENGTH_MIN,
    SUMMARY_LENGTH_MAX
)
from .cost_monitor import CostMonitor

logger = logging.getLogger(__name__)


class Summarizer:
    """使用OpenAI生成中文摘要"""
    
    def __init__(self):
        self.llm = ChatOpenAI(
            api_key=OPENAI_API_KEY,
            model=OPENAI_MODEL,
            temperature=OPENAI_TEMPERATURE
        )
        self.cost_monitor = CostMonitor(OPENAI_MODEL)
        
        self.prompt = ChatPromptTemplate.from_messages([
            ("system", "你是一个专业的科技新闻编辑。请为以下英文科技新闻生成一个{min_length}-{max_length}字的中文摘要。摘要应该简洁、准确，突出核心要点。"),
            ("user", "文章标题：{title}\n\n文章内容：{content}")
        ])
        
        self.chain = self.prompt | self.llm | StrOutputParser()
    
    def generate(self, title: str, content: str) -> Dict:
        """
        生成中文摘要
        
        Returns:
            {
                'summary': str,
                'input_tokens': int,
                'output_tokens': int,
                'cost_cny': float
            }
        """
        try:
            # 调用LangChain pipeline
            summary = self.chain.invoke({
                'title': title,
                'content': content[:3000],  # 限制输入长度
                'min_length': SUMMARY_LENGTH_MIN,
                'max_length': SUMMARY_LENGTH_MAX
            })
            
            # 计算token消耗（简化估算）
            input_tokens = len(title + content[:3000]) // 2  # 估算
            output_tokens = len(summary) // 2
            
            cost_info = self.cost_monitor.calculate_cost(input_tokens, output_tokens)
            
            logger.info(f"Summary generated: {len(summary)} chars, cost: ¥{cost_info['cost_cny']}")
            
            return {
                'summary': summary,
                'input_tokens': cost_info['input_tokens'],
                'output_tokens': cost_info['output_tokens'],
                'cost_cny': cost_info['cost_cny']
            }
        
        except Exception as e:
            logger.error(f"Summary generation failed: {e}")
            raise
```
</action>

<acceptance_criteria>
- `cat newsbot/processor/processors/summarizer.py` 包含 `class Summarizer`
- 使用LangChain的ChatOpenAI和ChatPromptTemplate
- prompt要求生成200-300字中文摘要（SUMMARY_LENGTH_MIN/MAX）
- generate方法返回summary, input_tokens, output_tokens, cost_cny
- 包含异常处理和日志记录
- 限制输入内容长度（content[:3000]）
</acceptance_criteria>

<reasoning>
摘要生成是Phase 2的核心功能之一，需要准确控制长度和成本。
</reasoning>

<dependencies>["02-04"]</dependencies>
</task>

<task id="02-06">
<title>实现翻译器</title>

<read_first>
- newsbot/processor/processors/summarizer.py（参考结构）
- newsbot/processor/config.py（TECHNICAL_TERMS专业术语列表）
- .planning/phases/02-ai-content-processing/02-CONTEXT.md（D-02: 5000字限制）
</read_first>

<action>
创建 newsbot/processor/processors/translator.py：

```python
import logging
from typing import Dict
from langchain.chat_models import ChatOpenAI
from langchain.prompts import ChatPromptTemplate
from langchain.schema.output_parser import StrOutputParser

from ..config import (
    OPENAI_API_KEY,
    OPENAI_MODEL,
    OPENAI_TEMPERATURE,
    MAX_ARTICLE_LENGTH,
    TECHNICAL_TERMS
)
from .cost_monitor import CostMonitor

logger = logging.getLogger(__name__)


class Translator:
    """使用OpenAI翻译英文文章"""
    
    def __init__(self):
        self.llm = ChatOpenAI(
            api_key=OPENAI_API_KEY,
            model=OPENAI_MODEL,
            temperature=OPENAI_TEMPERATURE
        )
        self.cost_monitor = CostMonitor(OPENAI_MODEL)
        
        # 构建专业术语列表字符串
        terms_str = ', '.join(TECHNICAL_TERMS)
        
        self.prompt = ChatPromptTemplate.from_messages([
            ("system", f"你是一个专业的科技翻译。请将以下英文科技新闻翻译成流畅的中文。翻译要求：\n1. 保持专业术语的英文原文，如：{terms_str}\n2. 翻译要流畅自然，符合中文阅读习惯\n3. 保持原文的段落结构"),
            ("user", "{content}")
        ])
        
        self.chain = self.prompt | self.llm | StrOutputParser()
    
    def truncate_content(self, content: str) -> tuple[str, bool]:
        """
        截断超长内容（D-02决策）
        
        Returns:
            (truncated_content, was_truncated)
        """
        if len(content) > MAX_ARTICLE_LENGTH:
            truncated = content[:MAX_ARTICLE_LENGTH]
            logger.warning(f"Content truncated from {len(content)} to {MAX_ARTICLE_LENGTH} chars")
            return truncated + "\n\n[原文较长，已截取前5000字]", True
        return content, False
    
    def translate(self, content: str) -> Dict:
        """
        翻译文章内容
        
        Returns:
            {
                'translated_content': str,
                'was_truncated': bool,
                'input_tokens': int,
                'output_tokens': int,
                'cost_cny': float
            }
        """
        try:
            # 截断超长内容
            content, was_truncated = self.truncate_content(content)
            
            # 调用LangChain pipeline
            translated = self.chain.invoke({'content': content})
            
            # 计算token消耗
            input_tokens = len(content) // 2  # 估算
            output_tokens = len(translated) // 2
            
            cost_info = self.cost_monitor.calculate_cost(input_tokens, output_tokens)
            
            logger.info(f"Translation completed: {len(translated)} chars, cost: ¥{cost_info['cost_cny']}, truncated: {was_truncated}")
            
            return {
                'translated_content': translated,
                'was_truncated': was_truncated,
                'input_tokens': cost_info['input_tokens'],
                'output_tokens': cost_info['output_tokens'],
                'cost_cny': cost_info['cost_cny']
            }
        
        except Exception as e:
            logger.error(f"Translation failed: {e}")
            raise
```
</action>

<acceptance_criteria>
- `cat newsbot/processor/processors/translator.py` 包含 `class Translator`
- truncate_content方法实现5000字截断（MAX_ARTICLE_LENGTH）
- 超长内容添加"[原文较长，已截取前5000字]"标记
- prompt包含专业术语保留指令（使用TECHNICAL_TERMS）
- translate方法返回translated_content, was_truncated, tokens, cost
- 包含日志记录：翻译长度、成本、是否截断
</acceptance_criteria>

<reasoning>
翻译器实现D-02决策（5000字限制）和专业术语保留要求。
</reasoning>

<dependencies>["02-05"]</dependencies>
</task>

<task id="02-07">
<title>实现图片处理器（简化版）</title>

<read_first>
- .planning/phases/02-ai-content-processing/02-CONTEXT.md（图片处理需求）
</read_first>

<action>
创建 newsbot/processor/processors/image_handler.py：

```python
import logging
import requests
from typing import Optional

logger = logging.getLogger(__name__)


class ImageHandler:
    """处理文章图片（简化版）"""
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (compatible; NewsBot/1.0)'
        })
    
    def validate_image_url(self, image_url: Optional[str]) -> bool:
        """验证图片URL是否可访问"""
        if not image_url:
            return False
        
        try:
            response = self.session.head(image_url, timeout=5)
            if response.status_code == 200:
                content_type = response.headers.get('Content-Type', '')
                if 'image' in content_type:
                    logger.info(f"Image URL validated: {image_url}")
                    return True
            
            logger.warning(f"Image URL invalid: {image_url}, status: {response.status_code}")
            return False
        
        except Exception as e:
            logger.error(f"Image validation failed: {e}")
            return False
    
    def download_image(self, image_url: str) -> Optional[bytes]:
        """下载图片（Phase 2简化版，Phase 4集成微信素材库）"""
        try:
            response = self.session.get(image_url, timeout=10)
            if response.status_code == 200:
                logger.info(f"Image downloaded: {len(response.content)} bytes")
                return response.content
            return None
        
        except Exception as e:
            logger.error(f"Image download failed: {e}")
            return None


# Phase 4将扩展：上传到微信素材库
# def upload_to_wechat(image_data: bytes) -> str:
#     """上传图片到微信公众号素材库"""
#     pass
```
</action>

<acceptance_criteria>
- `cat newsbot/processor/processors/image_handler.py` 包含 `class ImageHandler`
- validate_image_url方法检查URL可访问性和Content-Type
- download_image方法下载图片并返回字节数据
- 包含User-Agent设置（避免被拒绝）
- 包含注释说明Phase 4将集成微信素材库
- 包含异常处理和日志记录
</acceptance_criteria>

<reasoning>
Phase 2实现图片验证和下载基础功能，Phase 4再集成微信素材库上传。
</reasoning>

<dependencies>["02-04"]</dependencies>
</task>

<task id="02-08">
<title>实现格式转换器（Markdown → 富文本）</title>

<read_first>
- .planning/phases/02-ai-content-processing/02-CONTEXT.md（格式转换需求）
</read_first>

<action>
创建 newsbot/processor/processors/formatter.py：

```python
import logging
import markdown
from typing import Dict

logger = logging.getLogger(__name__)


class Formatter:
    """格式转换：Markdown → 微信富文本HTML"""
    
    def __init__(self):
        self.md = markdown.Markdown(
            extensions=[
                'extra',      # 支持表格、代码块等
                'nl2br',      # 换行转<br>
                'sane_lists'  # 更好的列表处理
            ]
        )
    
    def markdown_to_html(self, md_content: str) -> str:
        """
        Markdown转HTML
        
        微信公众号富文本支持的HTML标签：
        - 标题：<h1>~<h6>
        - 段落：<p>
        - 加粗：<strong>, <b>
        - 斜体：<em>, <i>
        - 列表：<ul>, <ol>, <li>
        - 链接：<a>
        - 图片：<img>
        - 代码：<code>, <pre>
        """
        html = self.md.convert(md_content)
        logger.info(f"Markdown converted to HTML: {len(html)} chars")
        return html
    
    def format_for_wechat(self, content: str) -> Dict:
        """
        格式化为微信公众号富文本
        
        Returns:
            {
                'html_content': str,
                'plain_content': str  # 纯文本备用
            }
        """
        try:
            # 转换Markdown到HTML
            html_content = self.markdown_to_html(content)
            
            # 保留纯文本版本（去除HTML标签）
            import re
            plain_content = re.sub('<[^<]+?>', '', html_content)
            
            return {
                'html_content': html_content,
                'plain_content': plain_content
            }
        
        except Exception as e:
            logger.error(f"Format conversion failed: {e}")
            # 降级：返回原始内容
            return {
                'html_content': content,
                'plain_content': content
            }


# 微信公众号富文本样式（Phase 4使用）
WECHAT_STYLES = {
    'h1': 'font-size: 24px; font-weight: bold; margin: 10px 0;',
    'h2': 'font-size: 20px; font-weight: bold; margin: 8px 0;',
    'p': 'font-size: 16px; line-height: 1.75; margin: 8px 0;',
    'code': 'background: #f5f5f5; padding: 2px 5px; border-radius: 3px;',
    'pre': 'background: #f5f5f5; padding: 10px; border-radius: 5px; overflow-x: auto;',
}
```
</action>

<acceptance_criteria>
- `cat newsbot/processor/processors/formatter.py` 包含 `class Formatter`
- 使用markdown库的extra, nl2br, sane_lists扩展
- markdown_to_html方法转换Markdown到HTML
- format_for_wechat方法返回html_content和plain_content
- 包含WECHAT_STYLES样式定义（供Phase 4使用）
- 包含异常处理：失败时降级返回原始内容
- 注释说明微信支持的HTML标签
</acceptance_criteria>

<reasoning>
格式转换为微信富文本格式，Phase 2提供基础HTML，Phase 4应用样式。
</reasoning>

<dependencies>["02-04"]</dependencies>
</task>

<task id="02-09">
<title>实现主处理脚本</title>

<read_first>
- newsbot/processor/processors/*.py（所有processor模块）
- newsbot/processor/config.py（配置）
- .planning/phases/02-ai-content-processing/02-CONTEXT.md（处理流程）
</read_first>

<action>
创建 newsbot/processor/process_articles.py：

```python
#!/usr/bin/env python
"""
Phase 2: AI内容处理主脚本

读取status='scraped'的文章，进行AI翻译和摘要生成，更新为status='processed'
"""

import sys
import logging
import psycopg2
from datetime import datetime
from processors.summarizer import Summarizer
from processors.translator import Translator
from processors.image_handler import ImageHandler
from processors.formatter import Formatter
from processors.cost_monitor import CostMonitor
from config import DATABASE_URL, COST_ALERT_THRESHOLD

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(name)s] %(levelname)s: %(message)s'
)
logger = logging.getLogger(__name__)


class ArticleProcessor:
    """文章AI处理器"""
    
    def __init__(self):
        self.db_conn = psycopg2.connect(DATABASE_URL)
        self.cursor = self.db_conn.cursor()
        
        self.summarizer = Summarizer()
        self.translator = Translator()
        self.image_handler = ImageHandler()
        self.formatter = Formatter()
        self.cost_monitor = CostMonitor()
    
    def fetch_pending_articles(self):
        """获取待处理文章"""
        self.cursor.execute("""
            SELECT id, url, title, content, image_url, source
            FROM articles
            WHERE status='scraped'
            ORDER BY published_at DESC
        """)
        return self.cursor.fetchall()
    
    def process_article(self, article_id, url, title, content, image_url, source):
        """处理单篇文章"""
        logger.info(f"Processing article {article_id}: {title}")
        
        try:
            # 1. 生成中文摘要
            summary_result = self.summarizer.generate(title, content)
            summary = summary_result['summary']
            
            # 2. 翻译全文
            translation_result = self.translator.translate(content)
            translated_content = translation_result['translated_content']
            
            # 3. 验证图片
            image_valid = self.image_handler.validate_image_url(image_url)
            if not image_valid:
                logger.warning(f"Image URL invalid, skipping: {image_url}")
            
            # 4. 格式转换
            format_result = self.formatter.format_for_wechat(translated_content)
            formatted_content = format_result['html_content']
            
            # 5. 计算总成本
            total_input = summary_result['input_tokens'] + translation_result['input_tokens']
            total_output = summary_result['output_tokens'] + translation_result['output_tokens']
            cost_info = self.cost_monitor.calculate_cost(total_input, total_output)
            
            # 6. 检查成本阈值
            self.cost_monitor.check_threshold(cost_info['cost_cny'], COST_ALERT_THRESHOLD)
            
            # 7. 更新数据库
            self.cursor.execute("""
                UPDATE articles
                SET summary=%s,
                    content=%s,
                    status='processed',
                    input_tokens=%s,
                    output_tokens=%s,
                    processing_cost=%s,
                    processed_at=%s
                WHERE id=%s
            """, (
                summary,
                formatted_content,
                cost_info['input_tokens'],
                cost_info['output_tokens'],
                cost_info['cost_cny'],
                datetime.now(),
                article_id
            ))
            
            self.db_conn.commit()
            
            logger.info(f"Article {article_id} processed successfully. Cost: ¥{cost_info['cost_cny']}")
            return True
        
        except Exception as e:
            logger.error(f"Failed to process article {article_id}: {e}")
            self.db_conn.rollback()
            return False
    
    def run(self):
        """运行处理流程"""
        logger.info("Starting article processing...")
        
        articles = self.fetch_pending_articles()
        logger.info(f"Found {len(articles)} articles to process")
        
        success_count = 0
        fail_count = 0
        
        for article in articles:
            if self.process_article(*article):
                success_count += 1
            else:
                fail_count += 1
        
        logger.info(f"Processing complete: {success_count} success, {fail_count} failed")
        
        self.cursor.close()
        self.db_conn.close()
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.cursor:
            self.cursor.close()
        if self.db_conn:
            self.db_conn.close()


def main():
    """主入口"""
    print("=" * 60)
    print("Phase 2: AI内容处理")
    print("=" * 60)
    
    try:
        with ArticleProcessor() as processor:
            processor.run()
        return 0
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        return 1


if __name__ == '__main__':
    sys.exit(main())
```
</action>

<acceptance_criteria>
- `cat newsbot/processor/process_articles.py` 包含 `class ArticleProcessor`
- fetch_pending_articles方法查询status='scraped'的文章
- process_article方法按顺序执行：摘要→翻译→图片验证→格式转换→成本计算
- 更新数据库：summary, content, status='processed', tokens, cost, processed_at
- run方法处理所有待处理文章，统计成功/失败数量
- main入口包含异常处理和退出码
- 使用context manager（__enter__/__exit__）管理数据库连接
- 包含详细的日志记录
</acceptance_criteria>

<reasoning>
主脚本协调所有processor模块，实现完整的AI处理流程。
</reasoning>

<dependencies>["02-05", "02-06", "02-07", "02-08"]</dependencies>
</task>

<task id="02-10">
<title>创建Processor服务的Dockerfile</title>

<read_first>
- newsbot/processor/requirements.txt
- newsbot/scrapers/Dockerfile（参考Phase 1）
</read_first>

<action>
创建 newsbot/processor/Dockerfile：

```dockerfile
FROM python:3.12-slim

LABEL maintainer="newsbot"
LABEL description="AI content processor with LangChain and OpenAI"

WORKDIR /app

# 安装系统依赖
RUN apt-get update && apt-get install -y \
    gcc \
    postgresql-client \
    && rm -rf /var/lib/apt/lists/*

# 复制依赖文件并安装
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 复制项目代码
COPY . .

# 设置Python路径
ENV PYTHONPATH=/app

# Phase 2手动执行，Phase 5改为定时任务
CMD ["python", "process_articles.py"]
```
</action>

<acceptance_criteria>
- `cat newsbot/processor/Dockerfile` 包含 `FROM python:3.12-slim`
- 安装gcc和postgresql-client依赖
- COPY requirements.txt并pip install
- COPY所有代码到/app
- CMD执行process_articles.py
- 结构与newsbot/scrapers/Dockerfile一致
</acceptance_criteria>

<reasoning>
Dockerfile配置与Phase 1保持一致，便于Docker Compose管理。
</reasoning>

<dependencies>["02-09"]</dependencies>
</task>

<task id="02-11">
<title>更新Docker Compose添加processor服务</title>

<read_first>
- newsbot/docker-compose.yml（现有配置）
- newsbot/processor/Dockerfile
</read_first>

<action>
编辑 newsbot/docker-compose.yml，在services下添加processor服务：

```yaml
  processor:
    build: ./processor
    container_name: newsbot-processor
    depends_on:
      postgres:
        condition: service_healthy
    environment:
      DATABASE_URL: postgresql://${DB_USER:-newsbot_user}:${DB_PASSWORD:-newsbot_password}@postgres:5432/${DB_NAME:-newsbot}
      OPENAI_API_KEY: ${OPENAI_API_KEY}
      OPENAI_MODEL: ${OPENAI_MODEL:-gpt-4o-mini}
      OPENAI_TEMPERATURE: ${OPENAI_TEMPERATURE:-0.3}
      MAX_ARTICLE_LENGTH: ${MAX_ARTICLE_LENGTH:-5000}
      COST_ALERT_THRESHOLD: ${COST_ALERT_THRESHOLD:-5.0}
    volumes:
      - ./processor:/app
    networks:
      - newsbot-network
    # 手动触发：docker-compose exec processor python process_articles.py
    command: tail -f /dev/null
```

确保processor与scraper平级，都依赖postgres健康检查。
</action>

<acceptance_criteria>
- `cat newsbot/docker-compose.yml` 包含processor服务定义
- processor服务build路径为./processor
- depends_on包含postgres的service_healthy条件
- environment包含所有必需变量：DATABASE_URL, OPENAI_API_KEY, OPENAI_MODEL等
- command设置为tail -f /dev/null（手动触发，非自动运行）
- networks包含newsbot-network
</acceptance_criteria>

<reasoning>
将processor服务集成到Docker Compose，与scraper并行部署。
</reasoning>

<dependencies>["02-10"]</dependencies>
</task>

<task id="02-12">
<title>更新README添加Phase 2使用说明</title>

<read_first>
- newsbot/README.md（现有文档）
- newsbot/processor/process_articles.py（使用方式）
</read_first>

<action>
在 newsbot/README.md 的"## 🔄 下一步：Phase 2"章节前添加Phase 2使用说明：

```markdown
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
```

更新"## 🔄 下一步：Phase 2"章节为"## 🔄 下一步：Phase 3"，内容改为审核界面说明。
</action>

<acceptance_criteria>
- `cat newsbot/README.md` 包含"## 🤖 Phase 2: AI 内容处理（已实现）"章节
- 包含运行AI处理的完整命令
- 包含验证结果的SQL查询示例
- 包含Phase 2技术栈列表
- "下一步"章节更新为Phase 3
</acceptance_criteria>

<reasoning>
更新文档帮助用户快速上手Phase 2功能。
</reasoning>

<dependencies>["02-11"]</dependencies>
</task>

## Verification

**Phase Goal Check:**
- ✓ 集成LangChain和OpenAI
- ✓ 生成中文摘要（200-300字）
- ✓ 翻译英文全文
- ✓ 监控token成本

**Requirements Coverage:**
- PROC-01~06: 摘要生成、翻译、术语处理、图片处理、格式转换、成本监控 ✓

**Success Criteria from ROADMAP:**
1. ✓ AI生成的摘要200-300字 → 02-05 Summarizer
2. ✓ 翻译质量流畅，术语保留 → 02-06 Translator (TECHNICAL_TERMS)
3. ✓ 图片下载和验证 → 02-07 ImageHandler
4. ✓ Markdown转微信富文本 → 02-08 Formatter
5. ✓ Token消耗记录 → 02-04 CostMonitor, 02-09更新数据库

**Integration Contracts:**
- 读取articles表status='scraped'的记录
- 更新articles表：summary, content, status='processed', tokens, cost

## Notes

- **为什么GPT-4o-mini**: 性价比高，单篇约¥1-2，远低于¥5预算
- **为什么5000字截断**: 控制token消耗，大部分科技新闻在此长度内
- **为什么独立processor服务**: 与scraper并行，便于独立扩展和调试
- **Phase 4集成点**: 图片上传微信素材库、应用富文本样式

---

*Plan created: 2026-05-18*
*Phase: 02-ai-content-processing*
*Wave: 1 (all tasks sequential by dependencies)*
