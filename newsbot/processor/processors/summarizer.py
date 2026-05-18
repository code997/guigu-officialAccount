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
            ("system", "你是一个专业的科技新闻编辑。请为以下英文科技新闻生成一个{min_length}-{max_length}字的中文摘要。摘要应该简洁、准确,突出核心要点。"),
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
