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
