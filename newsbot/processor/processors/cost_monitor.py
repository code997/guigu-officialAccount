import logging
from typing import Dict

logger = logging.getLogger(__name__)

# GPT-4o-mini定价（2026年）；Ollama 本地模型成本记为 0
PRICING = {
    'gpt-4o-mini': {
        'input': 0.00015,   # USD per 1K tokens
        'output': 0.0006,   # USD per 1K tokens
    },
}

USD_TO_CNY = 7.2  # 汇率


class CostMonitor:
    """监控OpenAI API token消耗和成本"""

    def __init__(self, model: str = 'gpt-4o-mini'):
        self.model = model
        self.pricing = PRICING.get(model)  # None => 本地 Ollama，成本为 0

    def calculate_cost(self, input_tokens: int, output_tokens: int) -> Dict:
        """
        计算token成本（Ollama 本地模型为 0）

        Returns:
            {
                'input_tokens': int,
                'output_tokens': int,
                'total_tokens': int,
                'cost_usd': float,
                'cost_cny': float
            }
        """
        if not self.pricing:
            cost_usd = 0.0
            cost_cny = 0.0
        else:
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
