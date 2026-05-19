"""Extract full article body from article HTML pages."""
import json
import re
import logging
from html import unescape

from parsel import Selector

logger = logging.getLogger(__name__)

MIN_ARTICLE_LENGTH = 300


def _join_paragraphs(parts: list[str]) -> str:
    paragraphs = [unescape(p.strip()) for p in parts if p and p.strip()]
    return '\n\n'.join(paragraphs)


def _text_from_html(html: str) -> str:
    return ' '.join(
        t.strip() for t in Selector(text=html).css('::text').getall() if t and t.strip()
    )


def extract_techcrunch_content(response) -> str:
    """TechCrunch: WordPress post content block."""
    selectors = [
        '.wp-block-post-content p::text',
        'motion.article-content p::text',
        '.article-content p::text',
        '.entry-content p::text',
    ]
    for css in selectors:
        body = _join_paragraphs(response.css(css).getall())
        if len(body) >= MIN_ARTICLE_LENGTH:
            return body

    # Fallback: all text in post content container
    for css in ('.wp-block-post-content ::text', 'motion.article-content ::text'):
        body = _join_paragraphs(response.css(css).getall())
        if len(body) >= MIN_ARTICLE_LENGTH:
            return body

    return ''


def _extract_verge_from_next_data(html: str) -> str:
    match = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', html, re.S)
    if not match:
        return ''

    try:
        data = json.loads(match.group(1))
    except json.JSONDecodeError:
        return ''

    paragraphs: list[str] = []

    def walk(obj):
        if isinstance(obj, dict):
            if obj.get('__typename') == 'CoreParagraphBlockType':
                for item in obj.get('paragraphContents') or []:
                    html_fragment = item.get('html') or ''
                    text = _text_from_html(html_fragment)
                    if text:
                        paragraphs.append(text)
            for value in obj.values():
                walk(value)
        elif isinstance(obj, list):
            for value in obj:
                walk(value)

    walk(data)
    return _join_paragraphs(paragraphs)


def extract_theverge_content(response) -> str:
    """The Verge: CMS markup in HTML, full body often in __NEXT_DATA__."""
    body = _extract_verge_from_next_data(response.text)
    if len(body) >= MIN_ARTICLE_LENGTH:
        return body

    css_parts = [
        '.duet--article--dangerously-set-cms-markup p::text',
        '.duet--article--dangerously-set-cms-markup ::text',
    ]
    for css in css_parts:
        parts = response.css(css).getall()
        cleaned = []
        for part in parts:
            text = part.strip()
            if not text or text.startswith('Image:') or text in ('Microsoft', 'The Verge'):
                continue
            if cleaned and cleaned[-1] == text:
                continue
            cleaned.append(text)
        body = _join_paragraphs(cleaned)
        if len(body) >= MIN_ARTICLE_LENGTH:
            return body

    return body


def extract_article_image(response) -> str | None:
    """Extract hero/og image URL from article page."""
    selectors = [
        'meta[property="og:image"]::attr(content)',
        'meta[name="og:image"]::attr(content)',
        'meta[property="twitter:image"]::attr(content)',
        'meta[name="twitter:image"]::attr(content)',
        'article img.wp-post-image::attr(src)',
        '.article-featured-image img::attr(src)',
        '.wp-block-post-featured-image img::attr(src)',
        '.duet--article--lede img::attr(src)',
        'figure.duet--article--article-body-image img::attr(src)',
    ]
    for css in selectors:
        url = response.css(css).get()
        if url and url.startswith('http'):
            return url
        if url and url.startswith('//'):
            return 'https:' + url
    return None


def extract_article_image(response) -> str | None:
    """Extract hero/og image URL from article page."""
    selectors = [
        'meta[property="og:image"]::attr(content)',
        'meta[name="og:image"]::attr(content)',
        'meta[property="twitter:image"]::attr(content)',
        'meta[name="twitter:image"]::attr(content)',
        'article img.wp-post-image::attr(src)',
        '.article-featured-image img::attr(src)',
        '.wp-block-post-featured-image img::attr(src)',
        '.duet--article--lede img::attr(src)',
        'figure.duet--article--article-body-image img::attr(src)',
    ]
    for css in selectors:
        url = response.css(css).get()
        if url and url.startswith('http'):
            return url
        if url and url.startswith('//'):
            return 'https:' + url
    return None
