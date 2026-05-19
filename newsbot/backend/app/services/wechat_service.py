"""微信公众号草稿与发布（素材上传 + draft/add + freepublish）。"""
import json
import logging
import re
import threading
import time
from io import BytesIO
from typing import Any, Dict, Optional

import httpx
import markdown
from PIL import Image

from app.config import settings
from app.services.wechat_title import fit_wechat_title, truncate_wechat_title  # noqa: F401

logger = logging.getLogger(__name__)

WECHAT_API = "https://api.weixin.qq.com/cgi-bin"

WECHAT_AUTHOR_MAX_BYTES = 8
WECHAT_DIGEST_MAX_BYTES = 60
WECHAT_SOURCE_URL_MAX_BYTES = 1024

# 微信要求 JSON 中直接传 UTF-8 中文，禁止 \uXXXX 转义（httpx json= 默认 ensure_ascii=True）
WECHAT_JSON_HEADERS = {"Content-Type": "application/json; charset=utf-8"}

# 稳定版 access_token 缓存（与 getAccessToken 隔离，进程内复用）
_TOKEN_CACHE_BUFFER_SEC = 300


class _StableTokenCache:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._entries: Dict[str, Dict[str, Any]] = {}

    def get(self, app_id: str) -> Optional[str]:
        with self._lock:
            entry = self._entries.get(app_id)
            if not entry:
                return None
            if entry["expires_at"] <= time.time() + _TOKEN_CACHE_BUFFER_SEC:
                return None
            return entry["token"]

    def set(self, app_id: str, token: str, expires_in: int) -> None:
        with self._lock:
            self._entries[app_id] = {
                "token": token,
                "expires_at": time.time() + max(int(expires_in), 60),
            }


_stable_token_cache = _StableTokenCache()


def post_wechat_json(
    client: httpx.Client,
    url: str,
    *,
    params: Optional[Dict[str, str]] = None,
    payload: Optional[Dict[str, Any]] = None,
) -> httpx.Response:
    body = json.dumps(payload or {}, ensure_ascii=False).encode("utf-8")
    return client.post(url, params=params, content=body, headers=WECHAT_JSON_HEADERS)


def truncate_utf8_bytes(text: str, max_bytes: int) -> str:
    text = text.strip()
    while text:
        if len(text.encode("utf-8")) <= max_bytes:
            return text
        text = text[:-1]
    return ""


def truncate_wechat_digest(text: str) -> str:
    return truncate_utf8_bytes(text, WECHAT_DIGEST_MAX_BYTES)


def truncate_source_url(url: str) -> str:
    """阅读原文链接，微信限制约 1KB。"""
    url = (url or "").strip()
    if not url:
        return ""
    return truncate_utf8_bytes(url, WECHAT_SOURCE_URL_MAX_BYTES)


def source_label(source: str) -> str:
    labels = {"techcrunch": "TechCrunch", "theverge": "The Verge"}
    return labels.get((source or "").lower(), source or "原文")


def build_preview_html(translated_content: str, source_url: str, source: str = "") -> str:
    """与发布草稿相同的正文 HTML（含转载声明），供审核预览。"""
    md = markdown.Markdown(extensions=["extra", "nl2br", "sane_lists"])
    html = md.convert(translated_content or "")
    return append_reprint_footer(html, source_url, source)


def append_reprint_footer(html: str, source_url: str, source: str) -> str:
    """非原创转载：正文末尾声明 + 与 content_source_url 呼应。"""
    url = truncate_source_url(source_url)
    if not url:
        return html
    name = source_label(source)
    footer = (
        '<hr style="margin:24px 0;border:none;border-top:1px solid #eee;" />'
        '<p style="color:#888;font-size:14px;line-height:1.6;">'
        f"本文由「硅谷信号」编译自 {name}，点击文末「阅读原文」或链接查看出处："
        f'<a href="{url}">{url}</a></p>'
    )
    return html + footer


def prepare_thumb_jpeg(image_bytes: bytes) -> bytes:
    img = Image.open(BytesIO(image_bytes))
    img = img.convert("RGB")
    img.thumbnail((900, 500))
    quality = 85
    while quality >= 30:
        buf = BytesIO()
        img.save(buf, format="JPEG", quality=quality)
        data = buf.getvalue()
        if len(data) <= 64 * 1024:
            return data
        quality -= 10
    return data


def prepare_content_jpeg(image_bytes: bytes, max_bytes: int = 1024 * 1024) -> bytes:
    """正文配图：jpg/png，单张不超过 1MB（uploadimg 限制）。"""
    img = Image.open(BytesIO(image_bytes))
    img = img.convert("RGB")
    img.thumbnail((1920, 1920))
    quality = 85
    data = b""
    while quality >= 40:
        buf = BytesIO()
        img.save(buf, format="JPEG", quality=quality)
        data = buf.getvalue()
        if len(data) <= max_bytes:
            return data
        quality -= 10
    return data


_IMG_SRC_RE = re.compile(
    r'(<img\b[^>]*\bsrc=["\'])([^"\']+)(["\'][^>]*>)',
    re.IGNORECASE,
)


def _is_wechat_image_url(url: str) -> bool:
    return "qpic.cn" in url or "wx.qlogo.cn" in url


class WeChatPublishService:
    def __init__(
        self,
        app_id: str,
        app_secret: str,
        auto_publish: bool = False,
        article_author: str = "硅谷信号",
    ):
        self.app_id = app_id
        self.app_secret = app_secret
        self.auto_publish = auto_publish
        self.article_author = article_author
        self._md = markdown.Markdown(
            extensions=["extra", "nl2br", "sane_lists"],
        )

    def is_configured(self) -> bool:
        return bool(self.app_id and self.app_secret)

    def get_access_token(self, force_refresh: bool = False) -> str:
        """
        使用稳定版接口 getStableAccessToken（POST /cgi-bin/stable_token）。
        普通模式下有效期内复用缓存，避免频繁请求。
        """
        if not force_refresh:
            cached = _stable_token_cache.get(self.app_id)
            if cached:
                return cached

        payload: Dict[str, Any] = {
            "grant_type": "client_credential",
            "appid": self.app_id,
            "secret": self.app_secret,
            "force_refresh": bool(force_refresh),
        }
        with httpx.Client(timeout=30.0) as client:
            resp = post_wechat_json(
                client,
                f"{WECHAT_API}/stable_token",
                payload=payload,
            )
        data = resp.json()
        logger.info(
            "stable_token response: errcode=%s expires_in=%s",
            data.get("errcode", 0),
            data.get("expires_in"),
        )
        errcode = data.get("errcode", 0)
        if errcode not in (0, None) and "access_token" not in data:
            raise RuntimeError(
                f"获取 stable access_token 失败（errcode {errcode}）: "
                f"{data.get('errmsg', data)}"
            )
        if "access_token" not in data:
            raise RuntimeError(f"获取 stable access_token 失败: {data}")

        token = data["access_token"]
        expires_in = int(data.get("expires_in", 7200))
        _stable_token_cache.set(self.app_id, token, expires_in)
        return token

    def markdown_to_html(self, content: str) -> str:
        self._md.reset()
        return self._md.convert(content)

    def upload_thumb(self, access_token: str, image_url: str) -> str:
        headers = {
            "User-Agent": (
                "Mozilla/5.0 (compatible; NewsBot/1.0; +https://example.com/bot)"
            ),
        }
        with httpx.Client(timeout=60.0, follow_redirects=True) as client:
            img_resp = client.get(image_url, headers=headers)
            img_resp.raise_for_status()
            thumb_bytes = prepare_thumb_jpeg(img_resp.content)

            for media_type in ("thumb", "image"):
                files = {"media": ("thumb.jpg", thumb_bytes, "image/jpeg")}
                upload_resp = client.post(
                    f"{WECHAT_API}/material/add_material",
                    params={"access_token": access_token, "type": media_type},
                    files=files,
                )
                result = upload_resp.json()
                if result.get("media_id"):
                    return result["media_id"]

        raise RuntimeError(f"上传封面失败: {result.get('errmsg', result)}")

    def upload_content_image(self, access_token: str, image_url: str) -> str:
        """上传图文正文图片（uploadimg），返回可在 content 中使用的 URL。"""
        headers = {
            "User-Agent": (
                "Mozilla/5.0 (compatible; NewsBot/1.0; +https://example.com/bot)"
            ),
        }
        with httpx.Client(timeout=60.0, follow_redirects=True) as client:
            img_resp = client.get(image_url, headers=headers)
            img_resp.raise_for_status()
            image_bytes = prepare_content_jpeg(img_resp.content)
            files = {"media": ("content.jpg", image_bytes, "image/jpeg")}
            upload_resp = client.post(
                f"{WECHAT_API}/media/uploadimg",
                params={"access_token": access_token},
                files=files,
            )
        data = upload_resp.json()
        if data.get("url"):
            logger.info("uploadimg ok: %s", data["url"][:80])
            return data["url"]
        raise RuntimeError(f"上传正文图片失败: {data.get('errmsg', data)}")

    def embed_wechat_images(
        self,
        access_token: str,
        html: str,
        cover_image_url: Optional[str] = None,
    ) -> str:
        """
        微信会过滤正文中的外链图片，需通过 uploadimg 换为 mmbiz.qpic.cn 地址。
        若无正文图，则将封面图插入正文顶部。
        """
        html = html or ""
        has_body_img = bool(_IMG_SRC_RE.search(html))

        if cover_image_url and not has_body_img:
            try:
                wx_url = self.upload_content_image(access_token, cover_image_url)
                lead = (
                    '<p style="text-align:center;margin:0 0 16px;">'
                    f'<img src="{wx_url}" style="max-width:100%;height:auto;" />'
                    "</p>"
                )
                html = lead + html
            except Exception as exc:
                logger.warning("插入封面正文图失败: %s", exc)

        def _replace_src(match: re.Match) -> str:
            prefix, src, suffix = match.group(1), match.group(2), match.group(3)
            if _is_wechat_image_url(src):
                return match.group(0)
            try:
                wx_url = self.upload_content_image(access_token, src)
                return f"{prefix}{wx_url}{suffix}"
            except Exception as exc:
                logger.warning("正文图片上传失败，已移除: %s (%s)", src, exc)
                return ""

        return _IMG_SRC_RE.sub(_replace_src, html)

    def _build_article_item(
        self,
        *,
        title: str,
        author: str,
        digest: str,
        html_content: str,
        source_url: str,
        thumb_media_id: str,
        source: str = "",
    ) -> Dict[str, Any]:
        original_url = truncate_source_url(source_url)
        if not original_url:
            raise ValueError("缺少原文链接 url，无法声明转载来源")

        item: Dict[str, Any] = {
            "article_type": "news",
            "title": fit_wechat_title(title),
            "content": html_content,
            # 非原创必填：对应公众号「阅读原文」
            "content_source_url": original_url,
            "thumb_media_id": thumb_media_id,
            "need_open_comment": 0,
            "only_fans_can_comment": 0,
        }

        digest_value = truncate_wechat_digest(digest)
        if digest_value:
            item["digest"] = digest_value

        author = author.strip()
        if author and len(author.encode("utf-8")) <= WECHAT_AUTHOR_MAX_BYTES:
            item["author"] = author
        elif author:
            logger.info(
                "作者 %r 超过微信 API 字节上限(%s)，已省略；读者将看到公众号名称",
                author,
                WECHAT_AUTHOR_MAX_BYTES,
            )

        return item

    def create_draft(
        self,
        access_token: str,
        *,
        title: str,
        author: str,
        digest: str,
        html_content: str,
        source_url: str,
        thumb_media_id: str,
        source: str = "",
    ) -> str:
        item = self._build_article_item(
            title=title,
            author=author,
            digest=digest,
            html_content=html_content,
            source_url=source_url,
            thumb_media_id=thumb_media_id,
            source=source,
        )
        payload = {"articles": [item]}

        with httpx.Client(timeout=90.0) as client:
            resp = post_wechat_json(
                client,
                f"{WECHAT_API}/draft/add",
                params={"access_token": access_token},
                payload=payload,
            )
        data = resp.json()
        logger.info("draft/add response: %s", data)
        if data.get("errcode", 0) != 0 and "media_id" not in data:
            raise RuntimeError(f"创建草稿失败: {data.get('errmsg', data)}")
        return data["media_id"]

    def submit_freepublish(self, access_token: str, media_id: str) -> Dict[str, Any]:
        """调用 freepublish/submit；返回微信原始 JSON（含 errcode）。"""
        with httpx.Client(timeout=60.0) as client:
            resp = post_wechat_json(
                client,
                f"{WECHAT_API}/freepublish/submit",
                params={"access_token": access_token},
                payload={"media_id": media_id},
            )
        data = resp.json()
        logger.info("freepublish/submit response: %s", data)
        return data

    @staticmethod
    def _publish_error_message(errcode: int, errmsg: str) -> str:
        if errcode == 48001:
            return (
                "草稿已保存到公众号草稿箱。freepublish/submit 返回 48001（api unauthorized）："
                "订阅号需企业认证后才可调用「发布草稿」接口；未认证请在 mp.weixin.qq.com "
                "草稿箱中手动发表。已填写阅读原文链接标注非原创出处。"
            )
        if errcode == 53504:
            return "草稿已保存。微信要求前往公众平台官网使用该草稿后再发表（errcode 53504）。"
        if errcode == 53505:
            return "草稿已保存。请先在公众平台官网手动保存草稿后再发表（errcode 53505）。"
        return f"草稿已保存。freepublish/submit 失败（errcode {errcode}）：{errmsg}"

    def get_publish_url(self, access_token: str, publish_id: str) -> Optional[str]:
        with httpx.Client(timeout=30.0) as client:
            resp = post_wechat_json(
                client,
                f"{WECHAT_API}/freepublish/get",
                params={"access_token": access_token},
                payload={"publish_id": publish_id},
            )
        data = resp.json()
        if data.get("errcode", 0) != 0:
            logger.warning("查询发表结果失败: %s", data)
            return None
        detail = data.get("publish_status") or data.get("article_detail") or {}
        if isinstance(detail, dict):
            return detail.get("article_url") or detail.get("url")
        return None

    def publish_article(self, article: Dict[str, Any]) -> Dict[str, Any]:
        if not article.get("translated_content"):
            raise ValueError("文章缺少翻译正文，无法发布")

        token = self.get_access_token()
        if not article.get("image_url"):
            raise ValueError("文章缺少封面图 image_url，无法创建图文")

        if not article.get("url"):
            raise ValueError("文章缺少原文 url，无法设置 content_source_url（非原创出处）")

        thumb_media_id = self.upload_thumb(token, article["image_url"])
        wechat_title = fit_wechat_title(article["title"])
        html = self.markdown_to_html(article["translated_content"])
        html = self.embed_wechat_images(token, html, article.get("image_url"))
        html = append_reprint_footer(html, article["url"], article.get("source", ""))
        media_id = self.create_draft(
            token,
            title=wechat_title,
            author=self.article_author,
            digest=article.get("summary") or "",
            html_content=html,
            source_url=article["url"],
            thumb_media_id=thumb_media_id,
            source=article.get("source", ""),
        )

        result: Dict[str, Any] = {
            "media_id": media_id,
            "wechat_title": wechat_title,
            "publish_id": None,
            "wechat_article_url": None,
            "draft_only": True,
            "message": "已保存到公众号草稿箱，请在微信公众平台后台确认发表",
        }

        if not self.auto_publish:
            return result

        pub = self.submit_freepublish(token, media_id)
        errcode = pub.get("errcode", 0)
        if errcode != 0:
            # 草稿已创建，不因发表接口失败而整体报错
            result["publish_error"] = pub
            result["message"] = self._publish_error_message(
                errcode, pub.get("errmsg", "")
            )
            return result

        publish_id = pub.get("publish_id")
        msg_data_id = pub.get("msg_data_id")
        result["publish_id"] = publish_id
        result["msg_data_id"] = msg_data_id
        result["draft_only"] = False
        # errcode=0 仅表示发布任务提交成功，最终状态以 PUBLISHJOBFINISH 事件为准
        result["message"] = (
            f"发布任务已提交（publish_id={publish_id}）。"
            "发表是否完成请留意公众平台事件推送或在后台查看。"
        )
        if publish_id:
            result["wechat_article_url"] = self.get_publish_url(token, publish_id)
            if result["wechat_article_url"]:
                result["message"] = (
                    f"发布任务已提交；当前查询到链接：{result['wechat_article_url']}"
                )
        return result


def get_wechat_service(
    app_id: str,
    app_secret: str,
    auto_publish: bool,
    article_author: str | None = None,
) -> WeChatPublishService:
    return WeChatPublishService(
        app_id,
        app_secret,
        auto_publish=auto_publish,
        article_author=article_author or settings.WECHAT_ARTICLE_AUTHOR,
    )
