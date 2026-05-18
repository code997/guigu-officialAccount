from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel
from app.services.auth_service import auth_service
from app.config import settings


router = APIRouter()


class LoginRequest(BaseModel):
    """Request model for login endpoint"""
    password: str


class LoginResponse(BaseModel):
    """Response model for successful login"""
    token: str
    expires_in: int


@router.post("/login", response_model=LoginResponse)
async def login(request: LoginRequest):
    """
    Authenticate user with password and return JWT token.

    Args:
        request: Login request containing password

    Returns:
        JWT token and expiration time

    Raises:
        HTTPException: 401 if password is incorrect
    """
    if not auth_service.verify_password(request.password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="密码错误"
        )

    token = auth_service.create_token()
    expires_in = settings.JWT_EXPIRATION_DAYS * 24 * 60 * 60  # Convert days to seconds

    return LoginResponse(token=token, expires_in=expires_in)
