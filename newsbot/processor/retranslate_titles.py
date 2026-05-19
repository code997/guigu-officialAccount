#!/usr/bin/env python
"""根据 original_title 或网页 og:title 重新生成完整中文标题。"""
import html
import logging
import re

import httpx
import psycopg2

from config import DATABASE_URL, PROCESS_ARTICLE_LIMIT
from processors.translator import Translator

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s: %(message)s")
logger = logging.getLogger(__name__)

USER_AGENT = "Mozilla/5.0 (compatible; NewsBot/1.0; +https://example.com/bot)"


def normalize_english_title(raw: str) -> str:
    title = html.unescape(raw or "").strip()
    title = re.sub(
        r"\s*[|\-–—]\s*(TechCrunch|The Verge)\s*$",
        "",
        title,
        flags=re.IGNORECASE,
    )
    return title.strip()


def fetch_english_title(url: str) -> str | None:
    try:
        resp = httpx.get(url, headers={"User-Agent": USER_AGENT}, timeout=30, follow_redirects=True)
        resp.raise_for_status()
        html = resp.text
        for pattern in (
            r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']',
            r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:title["\']',
            r"<title[^>]*>([^<]+)</title>",
        ):
            m = re.search(pattern, html, re.IGNORECASE)
            if m:
                return normalize_english_title(m.group(1))
    except Exception as exc:
        logger.warning("Fetch title failed %s: %s", url, exc)
    return None


def main():
    translator = Translator()
    conn = psycopg2.connect(DATABASE_URL)
    cur = conn.cursor()
    cur.execute("""
        SELECT id, url, title, original_title FROM articles
        WHERE status IN ('processed', 'pending_review', 'published')
        ORDER BY id
    """)
    rows = cur.fetchall()
    if PROCESS_ARTICLE_LIMIT > 0:
        rows = rows[:PROCESS_ARTICLE_LIMIT]

    ok, fail = 0, 0
    for article_id, url, title, original_title in rows:
        try:
            english = normalize_english_title(original_title) if original_title else None
            needs_fetch = (
                not english
                or english == title
                or "TechCrunch" in english
                or "The Verge" in english
            )
            if needs_fetch:
                fetched = fetch_english_title(url)
                if fetched:
                    english = fetched
                    cur.execute(
                        "UPDATE articles SET original_title = %s WHERE id = %s",
                        (english, article_id),
                    )
            if not english:
                english = normalize_english_title(title)

            result = translator.translate_title(english)
            cur.execute(
                "UPDATE articles SET title = %s WHERE id = %s",
                (result["translated_title"], article_id),
            )
            conn.commit()
            logger.info("Article %s: %r -> %r", article_id, english[:60], result["translated_title"])
            ok += 1
        except Exception as exc:
            conn.rollback()
            logger.error("Article %s failed: %s", article_id, exc)
            fail += 1

    cur.close()
    conn.close()
    logger.info("Done: %s updated, %s failed", ok, fail)


if __name__ == "__main__":
    main()
