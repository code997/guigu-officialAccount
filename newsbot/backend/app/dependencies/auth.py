"""JWT authentication dependency for protected routes."""
from fastapi import Header, HTTPException, status

from app.services.auth_service import auth_service


def verify_token_dependency(authorization: str = Header(None)) -> dict:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="未提供认证令牌",
        )
    token = authorization.split(" ", 1)[1]
    if not auth_service.verify_token(token):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="认证令牌无效或已过期",
        )
    return {"authenticated": True}
