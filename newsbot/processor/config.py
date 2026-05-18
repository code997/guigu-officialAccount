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
