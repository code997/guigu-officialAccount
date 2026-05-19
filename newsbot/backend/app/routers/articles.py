"""API routes for article management"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional

from app.config import settings
from app.database import get_db
from app.dependencies.auth import verify_token_dependency
from app.models.article import (
    ArticleResponse,
    ArticleDetailResponse,
    UpdateStatusRequest,
    PublishArticleResponse,
)
from app.services.article_service import article_service
from app.services.wechat_service import build_preview_html, get_wechat_service
from app.services.wechat_title import fit_wechat_title

router = APIRouter()


def _to_detail_response(article: dict) -> ArticleDetailResponse:
    return ArticleDetailResponse(
        **article,
        wechat_title=fit_wechat_title(article["title"]),
        preview_html=build_preview_html(
            article.get("translated_content") or "",
            article.get("url") or "",
            article.get("source") or "",
        ),
    )


def _wechat_service():
    return get_wechat_service(
        settings.WECHAT_APP_ID,
        settings.WECHAT_APP_SECRET,
        auto_publish=settings.WECHAT_AUTO_PUBLISH,
    )


@router.get("", response_model=List[ArticleResponse])
def get_articles(
    status: Optional[str] = Query(default="processed", description="Filter articles by status"),
    db: Session = Depends(get_db),
):
    articles = article_service.get_articles(db, status=status)
    return articles


@router.get("/recommended", response_model=List[ArticleResponse])
def get_recommended_articles(db: Session = Depends(get_db)):
    articles = article_service.get_recommended_articles(db)
    return articles


@router.get("/{article_id}", response_model=ArticleDetailResponse)
def get_article_by_id(article_id: int, db: Session = Depends(get_db)):
    article = article_service.get_article_by_id(db, article_id)
    if not article:
        raise HTTPException(status_code=404, detail="文章不存在")
    return _to_detail_response(article)


@router.put("/{article_id}/status", response_model=ArticleDetailResponse)
def update_article_status(
    article_id: int,
    body: UpdateStatusRequest,
    db: Session = Depends(get_db),
    _auth: dict = Depends(verify_token_dependency),
):
    article = article_service.update_article_status(db, article_id, body.status)
    if not article:
        raise HTTPException(status_code=404, detail="文章不存在")
    return _to_detail_response(article)


@router.post("/{article_id}/publish", response_model=PublishArticleResponse)
def publish_article_to_wechat(
    article_id: int,
    db: Session = Depends(get_db),
    _auth: dict = Depends(verify_token_dependency),
):
    wechat = _wechat_service()
    if not wechat.is_configured():
        raise HTTPException(status_code=503, detail="微信公众号未配置 AppID/AppSecret")

    article = article_service.get_article_by_id(db, article_id)
    if not article:
        raise HTTPException(status_code=404, detail="文章不存在")

    if article["status"] == "published":
        raise HTTPException(status_code=400, detail="文章已发布")

    try:
        result = wechat.publish_article(article)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    wechat_title = result.get("wechat_title") or fit_wechat_title(article["title"])

    if result.get("draft_only"):
        article_service.update_article_status(db, article_id, "pending_review")
        return PublishArticleResponse(
            success=True,
            message=result.get(
                "message",
                "已保存到公众号草稿箱，请在微信公众平台后台确认发表",
            ),
            media_id=result["media_id"],
            wechat_title=wechat_title,
            draft_only=True,
        )

    updated = article_service.mark_wechat_published(
        db,
        article_id,
        media_id=result["media_id"],
        wechat_article_url=result.get("wechat_article_url"),
    )

    return PublishArticleResponse(
        success=True,
        message=result.get("message", "已提交微信公众号发表"),
        media_id=result["media_id"],
        wechat_title=wechat_title,
        wechat_article_url=updated.get("wechat_article_url") if updated else None,
        draft_only=False,
    )
