import logging
from typing import Dict
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

from config import SUMMARY_LENGTH_MIN, SUMMARY_LENGTH_MAX, SUMMARY_INPUT_MAX_CHARS
from llm_factory import get_chat_model, get_model_name_for_cost
from .cost_monitor import CostMonitor

logger = logging.getLogger(__name__)


class Summarizer:
    """使用 LLM（Ollama / OpenAI）生成中文摘要"""

    def __init__(self):
        self.llm = get_chat_model()
        self.cost_monitor = CostMonitor(get_model_name_for_cost())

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
            content_for_summary = content[:SUMMARY_INPUT_MAX_CHARS] if SUMMARY_INPUT_MAX_CHARS > 0 else content
            summary = self.chain.invoke({
                'title': title,
                'content': content_for_summary,
                'min_length': SUMMARY_LENGTH_MIN,
                'max_length': SUMMARY_LENGTH_MAX
            })

            input_tokens = len(title + content_for_summary) // 2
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
