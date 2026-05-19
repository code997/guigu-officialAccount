import os

os.environ.setdefault("ADMIN_PASSWORD", "test_password_123")
os.environ.setdefault("JWT_SECRET_KEY", "test_secret_key_at_least_32_chars_long_123456")
os.environ["WECHAT_TITLE_USE_LLM"] = "0"

from app.services.wechat_title import (  # noqa: E402
    fit_wechat_title,
    wechat_title_fits,
    _fallback_fit_wechat_title,
)

ANTHROPIC_TITLE = (
    "Anthropic 已收购了用于开发工具的初创公司，"
    "该工具被 OpenAI、Google 和 Cloudflare 使用"
)


def test_long_title_does_not_cut_mid_word():
    assert not wechat_title_fits(ANTHROPIC_TITLE)
    result = fit_wechat_title(ANTHROPIC_TITLE)
    assert wechat_title_fits(result)
    assert not result.endswith("该工")
    assert "…" in result or len(result) < len(ANTHROPIC_TITLE)


def test_short_title_unchanged():
    short = "OpenAI 发布新模型"
    assert fit_wechat_title(short) == short


def test_fallback_ends_with_ellipsis_for_long_title():
    fb = _fallback_fit_wechat_title(ANTHROPIC_TITLE)
    assert wechat_title_fits(fb)
    assert fb.endswith("…")
