import bcrypt
import jwt
from datetime import datetime, timedelta, timezone
from app.core.config import settings
import secrets


# To hash password
def hash_password(password: str) -> str:
    password_bytes = password.encode("utf-8")[:72]
    hashed_bytes = bcrypt.hashpw(password_bytes, bcrypt.gensalt())

    return hashed_bytes.decode("utf-8")

# To compare login password hash against saved password hash
def verify_password(plain_password: str, hashed_password: str) -> bool:
    password_bytes = plain_password.encode("utf-8")[:72]
    hashed_bytes = hashed_password.encode("utf-8")
    
    return bcrypt.checkpw(password_bytes, hashed_bytes)


def create_access_token(data: dict, expires_delta: timedelta | None = None) -> str:
    # Generates a signed JWT access token
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES))
    to_encode.update({"exp": expire})

    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


# For API key and secret generation
def generate_api_credentials() -> tuple[str, str, str]:
    """Returns (api_key, raw_api_secret, hashed_api_secret)."""
    api_key = f"kotta_pk_{secrets.token_urlsafe(24)}"
    raw_secret = f"kotta_sk_{secrets.token_urlsafe(32)}"
    hashed_secret = hash_password(raw_secret)
    return api_key, raw_secret, hashed_secret