import logging
import re
from typing import Dict
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

from config import PRESERVE_TERMS, ORG_ACRONYMS
from llm_factory import get_chat_model, get_model_name_for_cost
from .cost_monitor import CostMonitor
from .wechat_title import wechat_title_fits

logger = logging.getLogger(__name__)

# 模型常把 OSHA 等错译成中文机构名，用于后处理纠正
_ACRONYM_WRONG_CN = {
    'OSHA': (
        '美国职业安全与健康管理局',
        '职业安全与健康管理局',
        '劳工部',
    ),
}


class Translator:
    """使用 LLM（Ollama / OpenAI）翻译英文文章"""

    def __init__(self):
        self.llm = get_chat_model()
        self.cost_monitor = CostMonitor(get_model_name_for_cost())

        terms_str = ', '.join(PRESERVE_TERMS)
        acronym_rule = (
            "政府机构、行业标准组织等英文缩写（如 OSHA、SEC、FDA、NASA）"
            "必须保留英文，不要翻译成中文全称或别称（例如不要把 OSHA 写成劳工部）。"
        )

        self.prompt = ChatPromptTemplate.from_messages([
            (
                "system",
                f"你是一个专业的科技翻译。请将以下英文科技新闻翻译成流畅的中文。翻译要求：\n"
                f"1. 保持下列英文原文：{terms_str}\n"
                f"2. {acronym_rule}\n"
                f"3. 翻译流畅自然，符合中文阅读习惯\n"
                f"4. 保持原文的段落结构",
            ),
            ("user", "{content}")
        ])

        self.chain = self.prompt | self.llm | StrOutputParser()

        self.title_prompt = ChatPromptTemplate.from_messages([
            (
                "system",
                f"将以下英文科技新闻标题完整翻译成自然的中文标题，不要缩写、省略或概括。"
                f"应保留原文全部信息点。下列词保留英文：{terms_str}。"
                f"{acronym_rule}"
                f"只输出翻译后的标题一行，不要引号、前缀或解释。",
            ),
            ("user", "{title}"),
        ])
        self.title_chain = self.title_prompt | self.llm | StrOutputParser()

        self.title_condense_prompt = ChatPromptTemplate.from_messages([
            (
                "system",
                "将以下中文科技新闻标题改写为适合微信公众号的标题。"
                "硬性限制：不超过 64 个字符，且 UTF-8 编码不超过 64 字节。"
                "必须是一句完整、通顺的中文，不得在词语中间断开；保留核心事实与重要英文专名。"
                "只输出标题一行，不要引号、前缀或解释。",
            ),
            ("user", "{title}"),
        ])
        self.title_condense_chain = (
            self.title_condense_prompt | self.llm | StrOutputParser()
        )

    @staticmethod
    def preserve_acronyms(source: str, translated: str) -> str:
        """从原文提取大写缩写，确保译文中保留（并纠正常见误译）。"""
        result = translated
        source_acronyms = set(re.findall(r'\b[A-Z]{2,}\b', source))
        source_acronyms.update(a for a in ORG_ACRONYMS if a in source.upper())

        for acr in source_acronyms:
            if acr in result:
                continue
            for wrong in _ACRONYM_WRONG_CN.get(acr, ()):
                if wrong in result:
                    result = result.replace(wrong, acr, 1)
                    break
        return result

    def condense_title(self, title: str) -> str:
        """将过长中文标题压缩为符合微信限制的完整短标题。"""
        condensed = self.title_condense_chain.invoke({"title": title}).strip()
        if len(condensed) >= 2 and condensed[0] == condensed[-1] and condensed[0] in '"\'「」':
            condensed = condensed[1:-1].strip()
        return condensed

    def translate_title(self, title: str) -> Dict:
        """翻译文章标题为中文。"""
        try:
            translated = self.title_chain.invoke({"title": title}).strip()
            if len(translated) >= 2 and translated[0] == translated[-1] and translated[0] in '"\'「」':
                translated = translated[1:-1].strip()
            translated = self.preserve_acronyms(title, translated)
            if not wechat_title_fits(translated):
                condensed = self.condense_title(translated)
                if wechat_title_fits(condensed):
                    logger.info(
                        "Title condensed for WeChat: %r -> %r",
                        translated[:50],
                        condensed,
                    )
                    translated = condensed

            input_tokens = len(title) // 2
            output_tokens = len(translated) // 2
            cost_info = self.cost_monitor.calculate_cost(input_tokens, output_tokens)

            logger.info(f"Title translated: {title!r} -> {translated!r}")
            return {
                "translated_title": translated,
                "input_tokens": cost_info["input_tokens"],
                "output_tokens": cost_info["output_tokens"],
                "cost_cny": cost_info["cost_cny"],
            }
        except Exception as e:
            logger.error(f"Title translation failed: {e}")
            raise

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
            translated = self.chain.invoke({'content': content})
            translated = self.preserve_acronyms(content, translated)

            # 计算token消耗
            input_tokens = len(content) // 2  # 估算
            output_tokens = len(translated) // 2

            cost_info = self.cost_monitor.calculate_cost(input_tokens, output_tokens)

            logger.info(f"Translation completed: {len(translated)} chars, cost: ¥{cost_info['cost_cny']}")

            return {
                'translated_content': translated,
                'was_truncated': False,
                'input_tokens': cost_info['input_tokens'],
                'output_tokens': cost_info['output_tokens'],
                'cost_cny': cost_info['cost_cny']
            }

        except Exception as e:
            logger.error(f"Translation failed: {e}")
            raise
