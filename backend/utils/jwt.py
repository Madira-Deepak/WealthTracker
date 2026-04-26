import jwt
import os
from datetime import datetime, timedelta, timezone
from dotenv import load_dotenv

load_dotenv()

SECRET = os.getenv("JWT_SECRET", "super_secret_key_change_me")
ALGORITHM = "HS256"
EXPIRY_HOURS = 72


def create_token(payload: dict) -> str:
    """Generate a signed JWT with an expiry."""
    data = payload.copy()
    data["exp"] = datetime.now(timezone.utc) + timedelta(hours=EXPIRY_HOURS)
    return jwt.encode(data, SECRET, algorithm=ALGORITHM)


def verify_token(token: str) -> dict | None:
    """Decode and verify a JWT. Returns the payload dict or None on failure."""
    try:
        return jwt.decode(token, SECRET, algorithms=[ALGORITHM])
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None