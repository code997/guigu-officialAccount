import os
from dotenv import load_dotenv

load_dotenv()

# LLM 配置：ollama（本地）或 openai（云端）
LLM_PROVIDER = os.getenv('LLM_PROVIDER', 'ollama')
OLLAMA_MODEL = os.getenv('OLLAMA_MODEL', 'qwen2.5:3b')
OLLAMA_BASE_URL = os.getenv('OLLAMA_BASE_URL', 'http://host.docker.internal:11434')
LLM_TEMPERATURE = float(os.getenv('LLM_TEMPERATURE', os.getenv('OPENAI_TEMPERATURE', '0.3')))
PROCESS_ARTICLE_LIMIT = int(os.getenv('PROCESS_ARTICLE_LIMIT', '0'))  # 0 = 使用 DAILY_SCRAPE_LIMIT
DAILY_SCRAPE_LIMIT = int(os.getenv('DAILY_SCRAPE_LIMIT', '10'))

# OpenAI配置（LLM_PROVIDER=openai 时使用）
OPENAI_API_KEY = os.getenv('OPENAI_API_KEY')
OPENAI_MODEL = os.getenv('OPENAI_MODEL', 'gpt-4o-mini')
OPENAI_TEMPERATURE = float(os.getenv('OPENAI_TEMPERATURE', '0.3'))

# 文章处理配置
# 摘要生成时送入模型的最大字数（仅影响摘要，不截断正文翻译）
SUMMARY_INPUT_MAX_CHARS = int(os.getenv('SUMMARY_INPUT_MAX_CHARS', '12000'))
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
    'Python', 'JavaScript', 'React', 'Docker', 'Kubernetes',
]

# 政府机构 / 行业标准等英文缩写：保留原文，不译成中文全称
ORG_ACRONYMS = [
    'OSHA', 'SEC', 'FDA', 'NASA', 'EPA', 'FTC', 'FCC', 'DOJ', 'FBI', 'CIA',
    'DHS', 'CDC', 'WHO', 'EU', 'UN', 'WTO', 'IMF', 'NATO',
]

PRESERVE_TERMS = TECHNICAL_TERMS + ORG_ACRONYMS
