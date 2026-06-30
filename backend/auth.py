"""
Simple JWT-based authentication helpers (Bonus feature).
Users are stored in-memory for the prototype.
"""
from __future__ import annotations

import os
from datetime import datetime, timedelta
from typing import Optional

from dotenv import load_dotenv
from jose import JWTError, jwt
from passlib.context import CryptContext

load_dotenv()

SECRET_KEY = os.getenv("JWT_SECRET_KEY", "change_me")
ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
EXPIRATION_MINUTES = int(os.getenv("JWT_EXPIRATION_MINUTES", "60"))

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# In-memory user store (prototype – would be a DB collection in production)
_users: dict[str, dict] = {}


def hash_password(plain: str) -> str:
    return pwd_context.hash(plain)


def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)


def register_user(username: str, password: str) -> bool:
    """Register a new user.  Returns True on success, False if username taken."""
    if username in _users:
        return False
    _users[username] = {"hashed_password": hash_password(password)}
    return True


def authenticate_user(username: str, password: str) -> Optional[str]:
    """Return a JWT token if credentials are valid, else None."""
    user = _users.get(username)
    if not user or not verify_password(password, user["hashed_password"]):
        return None
    payload = {
        "sub": username,
        "exp": datetime.utcnow() + timedelta(minutes=EXPIRATION_MINUTES),
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def decode_token(token: str) -> Optional[str]:
    """Decode a JWT and return the username, or None if invalid."""
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload.get("sub")
    except JWTError:
        return None
