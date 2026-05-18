from datetime import datetime, timedelta
from jose import jwt, JWTError
from app.config import settings


class AuthService:
    """Authentication service for password verification and JWT token management"""

    def verify_password(self, password: str) -> bool:
        """
        Verify if the provided password matches the admin password.

        Args:
            password: The password to verify

        Returns:
            True if password matches, False otherwise
        """
        return password == settings.ADMIN_PASSWORD

    def create_token(self) -> str:
        """
        Create a JWT token with expiration time.

        Returns:
            Signed JWT token string
        """
        expires_delta = timedelta(days=settings.JWT_EXPIRATION_DAYS)
        expire = datetime.utcnow() + expires_delta

        to_encode = {
            "exp": expire,
            "iat": datetime.utcnow(),
        }

        encoded_jwt = jwt.encode(
            to_encode,
            settings.JWT_SECRET_KEY,
            algorithm="HS256"
        )
        return encoded_jwt

    def verify_token(self, token: str) -> bool:
        """
        Verify if a JWT token is valid and not expired.

        Args:
            token: The JWT token to verify

        Returns:
            True if token is valid and not expired, False otherwise
        """
        try:
            payload = jwt.decode(
                token,
                settings.JWT_SECRET_KEY,
                algorithms=["HS256"]
            )
            # Check if token has expired
            exp = payload.get("exp")
            if exp is None:
                return False

            if datetime.fromtimestamp(exp) < datetime.utcnow():
                return False

            return True
        except JWTError:
            return False


auth_service = AuthService()
