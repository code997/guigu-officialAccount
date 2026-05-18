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
