"""API routes for article management"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from typing import List, Optional

from app.database import get_db
from app.models.article import ArticleResponse
from app.services.article_service import article_service

router = APIRouter()


@router.get("/", response_model=List[ArticleResponse])
def get_articles(
    status: Optional[str] = Query(default="processed", description="Filter articles by status"),
    db: Session = Depends(get_db)
):
    """
    Get list of articles filtered by status.

    Default behavior: returns articles with status='processed' (pending review).

    Args:
        status: Article status filter (scraped, processed, pending_review, published, rejected)
        db: Database session (injected)

    Returns:
        List[ArticleResponse]: Array of article objects
    """
    articles = article_service.get_articles(db, status=status)
    return articles


@router.get("/recommended", response_model=List[ArticleResponse])
def get_recommended_articles(db: Session = Depends(get_db)):
    """
    Get recommended articles based on quality criteria:
    - Published within last 24 hours
    - Content length between 500-3000 characters
    - Status: processed

    Args:
        db: Database session (injected)

    Returns:
        List[ArticleResponse]: Array of recommended article objects with is_recommended=True
    """
    articles = article_service.get_recommended_articles(db)
    return articles
