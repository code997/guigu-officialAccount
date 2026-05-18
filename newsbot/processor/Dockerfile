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
