import jwt
import uuid
from datetime import datetime, timedelta
from jwt import ExpiredSignatureError, InvalidTokenError

from app.config import settings


# ==========================================
# CREATE TOKENS
# ==========================================
def create_access_token(user_id: int) -> str:
    """
    Genera un token JWT di accesso (durata breve).
    """
    expire = datetime.utcnow() + timedelta(minutes=settings.JWT_ACCESS_EXPIRE_MIN)

    payload = {
        "sub": str(user_id),        # user ID
        "exp": expire,              # expiration time
        "iat": datetime.utcnow(),   # issued at
        "type": "access",
        "jti": str(uuid.uuid4()),   # unique token ID (utile per revoke)
    }

    return jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)


def create_refresh_token(user_id: int) -> str:
    """
    Genera un token JWT di refresh (durata lunga).
    """
    expire = datetime.utcnow() + timedelta(minutes=settings.JWT_REFRESH_EXPIRE_MIN)

    payload = {
        "sub": str(user_id),
        "exp": expire,
        "iat": datetime.utcnow(),
        "type": "refresh",
        "jti": str(uuid.uuid4()),
    }

    return jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)


# ==========================================
# DECODE TOKENS
# ==========================================
def decode_token(token: str) -> dict:
    """
    Decodifica qualsiasi token JWT (access o refresh).
    Lancia errori chiari in caso di token invalido.
    """
    try:
        return jwt.decode(
            token,
            settings.JWT_SECRET,
            algorithms=[settings.JWT_ALGORITHM],
        )
    except ExpiredSignatureError:
        raise ValueError("Token expired")
    except InvalidTokenError:
        raise ValueError("Invalid token")


def decode_access_token(token: str) -> dict:
    """
    Decodifica un access token e verifica il tipo.
    """
    payload = decode_token(token)
    if payload.get("type") != "access":
        raise ValueError("Invalid access token")
    return payload


def decode_refresh_token(token: str) -> dict:
    """
    Decodifica un refresh token e verifica il tipo.
    """
    payload = decode_token(token)
    if payload.get("type") != "refresh":
        raise ValueError("Invalid refresh token")
    return payload


# ==========================================
# TOKEN HELPER
# ==========================================
def extract_bearer_token(authorization_header: str | None) -> str:
    """
    Estrae il token JWT dal formato standard:
    'Authorization: Bearer <token>'
    """
    if not authorization_header:
        raise ValueError("Missing Authorization header")

    if not authorization_header.startswith("Bearer "):
        raise ValueError("Invalid Authorization format")

    return authorization_header.split(" ")[1]
