"""微信公众号标题长度校验与压缩（超限时用 LLM 总结，避免硬截断）。"""
from __future__ import annotations

import logging
import re
from functools import lru_cache
from typing import Optional

import httpx

from app.config import settings

logger = logging.getLogger(__name__)

WECHAT_TITLE_MAX_CHARS = 64
WECHAT_TITLE_MAX_BYTES = 64

_BOUNDARY_CHARS = "，。、；：！？,.;:!?… "
_TITLE_QUOTE_CHARS = '"\'「」“”‘’'


def wechat_title_fits(text: str) -> bool:
    text = (text or "").strip()
    if not text:
        return False
    return (
        len(text) <= WECHAT_TITLE_MAX_CHARS
        and len(text.encode("utf-8")) <= WECHAT_TITLE_MAX_BYTES
    )


def _strip_title_quotes(text: str) -> str:
    text = (text or "").strip()
    if len(text) >= 2 and text[0] == text[-1] and text[0] in _TITLE_QUOTE_CHARS:
        return text[1:-1].strip()
    return text


def _fallback_fit_wechat_title(text: str) -> str:
    """LLM 不可用时的兜底：在标点处截断并加省略号，避免半句话。"""
    text = _strip_title_quotes(text.strip())
    if not text:
        return "无标题"
    if wechat_title_fits(text):
        return text

    candidate = text
    while candidate and not wechat_title_fits(candidate + "…"):
        candidate = candidate[:-1]

    cut = candidate.rstrip(_BOUNDARY_CHARS)
    for punct in "，。、；：！？,.;:!?":
        idx = cut.rfind(punct)
        if idx > len(cut) // 3:
            cut = cut[: idx + 1]
            break

    cut = cut.rstrip(_BOUNDARY_CHARS)
    if not cut:
        cut = text[: min(WECHAT_TITLE_MAX_CHARS, 20)]

    result = cut + "…" if cut != text else cut
    while result and not wechat_title_fits(result):
        result = result[:-1].rstrip(_BOUNDARY_CHARS)
    return result or "无标题"


def _condense_via_ollama(text: str) -> Optional[str]:
    base_url = (settings.OLLAMA_BASE_URL or "").rstrip("/")
    model = settings.OLLAMA_MODEL
    if not base_url or not settings.WECHAT_TITLE_USE_LLM:
        return None

    prompt = (
        "将以下中文科技新闻标题改写为适合微信公众号发表的标题。\n"
        f"硬性限制：不超过 {WECHAT_TITLE_MAX_CHARS} 个字符，且 UTF-8 编码不超过 {WECHAT_TITLE_MAX_BYTES} 字节。\n"
        "要求：必须是一句完整、通顺的中文，不得在词语中间断开；保留核心事实与重要英文专名（如 Anthropic、OpenAI）。\n"
        "只输出标题一行，不要引号、前缀或解释。\n\n"
        f"原标题：{text}"
    )
    try:
        with httpx.Client(timeout=90.0) as client:
            resp = client.post(
                f"{base_url}/api/chat",
                json={
                    "model": model,
                    "messages": [{"role": "user", "content": prompt}],
                    "stream": False,
                    "options": {"temperature": 0.2},
                },
            )
            resp.raise_for_status()
            raw = (resp.json().get("message") or {}).get("content") or ""
    except Exception as exc:
        logger.warning("Ollama title condense failed: %s", exc)
        return None

    condensed = _strip_title_quotes(raw.splitlines()[0].strip())
    condensed = re.sub(r"^(标题[:：]\s*)", "", condensed)
    if wechat_title_fits(condensed):
        return condensed

    strict_prompt = (
        f"把标题缩短到 {WECHAT_TITLE_MAX_BYTES} 字节以内，保持语义完整，只输出标题：\n{condensed}"
    )
    try:
        with httpx.Client(timeout=60.0) as client:
            resp = client.post(
                f"{base_url}/api/chat",
                json={
                    "model": model,
                    "messages": [{"role": "user", "content": strict_prompt}],
                    "stream": False,
                    "options": {"temperature": 0.1},
                },
            )
            resp.raise_for_status()
            raw = (resp.json().get("message") or {}).get("content") or ""
        condensed2 = _strip_title_quotes(raw.splitlines()[0].strip())
        if wechat_title_fits(condensed2):
            return condensed2
    except Exception as exc:
        logger.warning("Ollama title condense retry failed: %s", exc)

    return condensed if wechat_title_fits(condensed) else None


@lru_cache(maxsize=512)
def fit_wechat_title(text: str) -> str:
    """
    返回符合微信草稿箱限制的标题。
    未超限则原样返回；超限则优先用 LLM 压缩为完整短标题，失败再标点处截断。
    """
    text = _strip_title_quotes((text or "").strip())
    if not text:
        return "无标题"
    if wechat_title_fits(text):
        return text

    condensed = _condense_via_ollama(text)
    if condensed:
        logger.info("WeChat title condensed: %r -> %r", text[:40], condensed)
        return condensed

    fallback = _fallback_fit_wechat_title(text)
    logger.info("WeChat title fallback fit: %r -> %r", text[:40], fallback)
    return fallback


def truncate_wechat_title(text: str) -> str:
    """兼容旧名；请使用 fit_wechat_title。"""
    return fit_wechat_title(text)
