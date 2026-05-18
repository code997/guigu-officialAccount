"""Business logic for article queries and filtering"""
from sqlalchemy.orm import Session
from sqlalchemy import text, func
from datetime import datetime, timedelta
from typing import List, Optional


class ArticleService:
    """Service class for article-related operations"""

    def get_articles(self, db: Session, status: Optional[str] = None) -> List[dict]:
        """
        Get articles from the database, optionally filtered by status.

        Args:
            db: SQLAlchemy database session
            status: Optional status filter (e.g., 'processed', 'pending_review')

        Returns:
            List of article dictionaries with fields: id, title, summary, source,
            published_at, status, url
        """
        query = """
            SELECT id, title, summary, source, published_at, status, url
            FROM articles
        """

        if status:
            query += " WHERE status = :status"

        query += " ORDER BY published_at DESC"

        result = db.execute(text(query), {"status": status} if status else {})
        rows = result.fetchall()

        # Convert rows to dictionaries
        articles = []
        for row in rows:
            articles.append({
                "id": row[0],
                "title": row[1],
                "summary": row[2] or "",  # Handle NULL summaries
                "source": row[3],
                "published_at": row[4],
                "status": row[5],
                "url": row[6],
                "is_recommended": False
            })

        return articles

    def get_recommended_articles(self, db: Session) -> List[dict]:
        """
        Get recommended articles matching specific criteria:
        - Status: 'processed'
        - Published within last 24 hours
        - Content length between 500 and 3000 characters

        Args:
            db: SQLAlchemy database session

        Returns:
            List of article dictionaries with is_recommended=True
        """
        # Calculate 24 hours ago timestamp
        twenty_four_hours_ago = datetime.now() - timedelta(hours=24)

        query = """
            SELECT id, title, summary, source, published_at, status, url
            FROM articles
            WHERE status = :status
              AND published_at >= :time_threshold
              AND LENGTH(content) BETWEEN :min_length AND :max_length
            ORDER BY published_at DESC
        """

        result = db.execute(
            text(query),
            {
                "status": "processed",
                "time_threshold": twenty_four_hours_ago,
                "min_length": 500,
                "max_length": 3000
            }
        )
        rows = result.fetchall()

        # Convert rows to dictionaries
        articles = []
        for row in rows:
            articles.append({
                "id": row[0],
                "title": row[1],
                "summary": row[2] or "",
                "source": row[3],
                "published_at": row[4],
                "status": row[5],
                "url": row[6],
                "is_recommended": True  # Mark as recommended
            })

        return articles


# Singleton instance
article_service = ArticleService()
