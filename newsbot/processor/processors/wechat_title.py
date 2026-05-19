"""微信公众号标题长度（与 backend wechat_title 规则一致）。"""

WECHAT_TITLE_MAX_CHARS = 64
WECHAT_TITLE_MAX_BYTES = 64


def wechat_title_fits(text: str) -> bool:
    text = (text or "").strip()
    if not text:
        return False
    return (
        len(text) <= WECHAT_TITLE_MAX_CHARS
        and len(text.encode("utf-8")) <= WECHAT_TITLE_MAX_BYTES
    )
