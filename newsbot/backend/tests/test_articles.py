import pytest
from fastapi.testclient import TestClient
from datetime import datetime, timedelta
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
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
