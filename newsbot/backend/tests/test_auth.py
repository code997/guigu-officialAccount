import pytest
import os

# Set test environment variables BEFORE importing app
os.environ["ADMIN_PASSWORD"] = "test_password_123"
os.environ["JWT_SECRET_KEY"] = "test_secret_key_at_least_32_chars_long_123456"
os.environ["JWT_EXPIRATION_DAYS"] = "7"

from fastapi.testclient import TestClient
from app.main import app


@pytest.fixture
def client():
    """Test client fixture"""
    with TestClient(app) as c:
        yield c


def test_health_check(client):
    """Health check endpoint should return 200"""
    response = client.get("/api/health")
    assert response.status_code == 200
    assert "status" in response.json()


def test_login_success(client):
    """Correct password should return JWT token"""
    response = client.post(
        "/api/auth/login",
        json={"password": "test_password_123"}
    )
    assert response.status_code == 200
    data = response.json()
    assert "token" in data
    assert "expires_in" in data
    assert data["expires_in"] == 604800  # 7 days in seconds
    assert len(data["token"]) > 0


def test_login_failure(client):
    """Incorrect password should return 401"""
    response = client.post(
        "/api/auth/login",
        json={"password": "wrong_password"}
    )
    assert response.status_code == 401
    data = response.json()
    assert data["detail"] == "密码错误"


def test_token_contains_expiration(client):
    """JWT token should contain exp field with 7-day expiration"""
    from jose import jwt
    from datetime import datetime, timedelta, timezone

    # Login to get token
    response = client.post(
        "/api/auth/login",
        json={"password": "test_password_123"}
    )
    assert response.status_code == 200
    token = response.json()["token"]

    # Decode token without verification to check exp
    decoded = jwt.decode(
        token,
        "test_secret_key_at_least_32_chars_long_123456",
        algorithms=["HS256"]
    )

    assert "exp" in decoded

    # Check exp is approximately 7 days from now (within 1 minute tolerance)
    exp_time = datetime.fromtimestamp(decoded["exp"], tz=timezone.utc)
    expected_time = datetime.now(timezone.utc) + timedelta(days=7)
    time_diff = abs((exp_time - expected_time).total_seconds())
    assert time_diff < 60  # Within 1 minute
