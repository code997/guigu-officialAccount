import os
import pytest
from datetime import datetime, timedelta
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

os.environ["ADMIN_PASSWORD"] = "test_password_123"
os.environ["JWT_SECRET_KEY"] = "test_secret_key_at_least_32_chars_long_123456"

from fastapi.testclient import TestClient
from app.main import app
from app.database import get_db

# Test database setup
TEST_DATABASE_URL = "sqlite:///./test.db"
engine = create_engine(TEST_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db
client = TestClient(app)


@pytest.fixture(autouse=True)
def setup_database():
    """Create tables and clean up before each test"""
    # Create articles table
    with engine.connect() as conn:
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS articles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                url TEXT NOT NULL UNIQUE,
                url_hash VARCHAR(32) NOT NULL UNIQUE,
                source VARCHAR(50) NOT NULL,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                summary TEXT,
                image_url TEXT,
                published_at TIMESTAMP NOT NULL,
                scraped_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                status VARCHAR(20) DEFAULT 'scraped',
                translated_content TEXT,
                input_tokens INTEGER,
                output_tokens INTEGER,
                processing_cost DECIMAL(10,4),
                processed_at TIMESTAMP,
                wechat_media_id TEXT,
                wechat_article_url TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """))
        conn.commit()

    yield

    # Clean up after test
    with engine.connect() as conn:
        conn.execute(text("DELETE FROM articles"))
        conn.commit()


def test_get_articles_empty():
    """Test GET /api/articles returns empty array when no articles exist"""
    response = client.get("/api/articles")
    assert response.status_code == 200
    assert response.json() == []


def test_get_articles_with_status():
    """Test GET /api/articles filters by status parameter"""
    # Insert test data
    with engine.connect() as conn:
        # Insert processed article
        conn.execute(text("""
            INSERT INTO articles (url, url_hash, source, title, content, summary, published_at, status)
            VALUES (:url, :url_hash, :source, :title, :content, :summary, :published_at, :status)
        """), {
            "url": "https://techcrunch.com/test1",
            "url_hash": "hash1",
            "source": "techcrunch",
            "title": "Test Article 1",
            "content": "Content 1",
            "summary": "Summary 1",
            "published_at": datetime.now(),
            "status": "processed"
        })

        # Insert scraped article
        conn.execute(text("""
            INSERT INTO articles (url, url_hash, source, title, content, published_at, status)
            VALUES (:url, :url_hash, :source, :title, :content, :published_at, :status)
        """), {
            "url": "https://techcrunch.com/test2",
            "url_hash": "hash2",
            "source": "techcrunch",
            "title": "Test Article 2",
            "content": "Content 2",
            "published_at": datetime.now(),
            "status": "scraped"
        })
        conn.commit()

    # Query for processed articles only
    response = client.get("/api/articles?status=processed")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["status"] == "processed"
    assert data[0]["title"] == "Test Article 1"


def test_get_recommended_articles():
    """Test GET /api/articles/recommended returns articles matching recommendation criteria"""
    now = datetime.now()
    yesterday = now - timedelta(hours=12)
    two_days_ago = now - timedelta(days=2)

    with engine.connect() as conn:
        # Article 1: Should be recommended (recent + good length)
        conn.execute(text("""
            INSERT INTO articles (url, url_hash, source, title, content, summary, published_at, status)
            VALUES (:url, :url_hash, :source, :title, :content, :summary, :published_at, :status)
        """), {
            "url": "https://techcrunch.com/rec1",
            "url_hash": "rechash1",
            "source": "techcrunch",
            "title": "Recommended Article 1",
            "content": "A" * 1000,  # 1000 characters (within 500-3000)
            "summary": "Summary for recommended article",
            "published_at": yesterday,
            "status": "processed"
        })

        # Article 2: Should NOT be recommended (too old)
        conn.execute(text("""
            INSERT INTO articles (url, url_hash, source, title, content, published_at, status)
            VALUES (:url, :url_hash, :source, :title, :content, :published_at, :status)
        """), {
            "url": "https://techcrunch.com/old1",
            "url_hash": "oldhash1",
            "source": "techcrunch",
            "title": "Old Article",
            "content": "B" * 1000,
            "published_at": two_days_ago,
            "status": "processed"
        })

        # Article 3: Should NOT be recommended (content too short)
        conn.execute(text("""
            INSERT INTO articles (url, url_hash, source, title, content, published_at, status)
            VALUES (:url, :url_hash, :source, :title, :content, :published_at, :status)
        """), {
            "url": "https://techcrunch.com/short1",
            "url_hash": "shorthash1",
            "source": "techcrunch",
            "title": "Short Article",
            "content": "C" * 100,  # Too short
            "published_at": yesterday,
            "status": "processed"
        })

        # Article 4: Should NOT be recommended (content too long)
        conn.execute(text("""
            INSERT INTO articles (url, url_hash, source, title, content, published_at, status)
            VALUES (:url, :url_hash, :source, :title, :content, :published_at, :status)
        """), {
            "url": "https://techcrunch.com/long1",
            "url_hash": "longhash1",
            "source": "techcrunch",
            "title": "Long Article",
            "content": "D" * 5000,  # Too long
            "published_at": yesterday,
            "status": "processed"
        })

        conn.commit()

    # Query recommended articles
    response = client.get("/api/articles/recommended")
    assert response.status_code == 200
    data = response.json()

    # Should return only 1 article
    assert len(data) == 1
    assert data[0]["title"] == "Recommended Article 1"
    assert data[0]["is_recommended"] is True


def test_get_article_by_id_success():
    """Test GET /api/articles/{id} returns full article detail"""
    with engine.connect() as conn:
        conn.execute(text("""
            INSERT INTO articles (
                url, url_hash, source, title, content, summary,
                translated_content, published_at, status
            )
            VALUES (
                :url, :url_hash, :source, :title, :content, :summary,
                :translated_content, :published_at, :status
            )
        """), {
            "url": "https://techcrunch.com/detail1",
            "url_hash": "detailhash1",
            "source": "techcrunch",
            "title": "Detail Article",
            "content": "Original English content",
            "summary": "中文摘要",
            "translated_content": "# 中文标题\n\n翻译后的正文内容",
            "published_at": datetime.now(),
            "status": "processed",
        })
        conn.commit()

        result = conn.execute(text("SELECT id FROM articles WHERE url_hash = 'detailhash1'"))
        article_id = result.fetchone()[0]

    response = client.get(f"/api/articles/{article_id}")
    assert response.status_code == 200
    data = response.json()
    assert data["title"] == "Detail Article"
    assert data["translated_content"] == "# 中文标题\n\n翻译后的正文内容"
    assert data["content"] == "Original English content"
    assert data["summary"] == "中文摘要"


def test_get_article_by_id_not_found():
    """Test GET /api/articles/{id} returns 404 for non-existent article"""
    response = client.get("/api/articles/99999")
    assert response.status_code == 404
    assert response.json()["detail"] == "文章不存在"


def _get_auth_token():
    login = client.post("/api/auth/login", json={"password": "test_password_123"})
    return login.json()["token"]


def test_update_status_without_token():
    response = client.put("/api/articles/1/status", json={"status": "rejected"})
    assert response.status_code == 401


def test_update_status_success():
    with engine.connect() as conn:
        conn.execute(text("""
            INSERT INTO articles (
                url, url_hash, source, title, content, summary,
                translated_content, published_at, status
            )
            VALUES (
                :url, :url_hash, :source, :title, :content, :summary,
                :translated_content, :published_at, :status
            )
        """), {
            "url": "https://techcrunch.com/status1",
            "url_hash": "statushash1",
            "source": "techcrunch",
            "title": "Status Test",
            "content": "content",
            "summary": "摘要",
            "translated_content": "正文",
            "published_at": datetime.now(),
            "status": "processed",
        })
        conn.commit()
        row = conn.execute(text("SELECT id FROM articles WHERE url_hash = 'statushash1'"))
        article_id = row.fetchone()[0]

    token = _get_auth_token()
    response = client.put(
        f"/api/articles/{article_id}/status",
        json={"status": "rejected"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    assert response.json()["status"] == "rejected"
