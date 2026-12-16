"""
Password hashing + JWT helpers.

Express comparison:
    bcrypt.hash(password, 10)          -> hash_password()
    bcrypt.compare(password, hash)     -> verify_password()
    jwt.sign(payload, SECRET, {...})   -> create_access_token()
    jwt.verify(token, SECRET)          -> decode_access_token()

Auth flow:
    1. Register: password -> hash -> save hash in DB.
    2. Login: compare given password with saved hash.
       If correct, create a JWT containing the user id ("sub" claim).
    3. Protected request: client sends  Authorization: Bearer <token>
       Server verifies signature + expiry, reads user id, loads user.
"""

import os
from datetime import datetime, timedelta, timezone

import jwt  # PyJWT
from pwdlib import PasswordHash


# Argon2 hashing (pwdlib's recommended setup). Modern replacement for bcrypt.
password_hash = PasswordHash.recommended()

SECRET_KEY = os.getenv("SECRET_KEY", "dev-only-change-me-in-production")
ALGORITHM = os.getenv("ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60"))


def hash_password(password: str) -> str:
    """Plain password -> hash. The plain password is never stored."""
    return password_hash.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """True if the plain password matches the stored hash."""
    return password_hash.verify(plain_password, hashed_password)


def create_access_token(user_id: int) -> str:
    """
    Create a signed JWT.
    Payload: sub = subject (user id, must be a string in JWT),
             exp = expiry time. PyJWT checks exp automatically on decode.
    """
    expire = datetime.now(timezone.utc) + timedelta(
        minutes=ACCESS_TOKEN_EXPIRE_MINUTES
    )
    payload = {"sub": str(user_id), "exp": expire}
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def decode_access_token(token: str) -> int | None:
    """
    Verify a JWT and return the user id inside it.
    Returns None for expired, tampered, or malformed tokens
    (the caller turns that into a 401 response).
    """
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = payload.get("sub")
        return int(user_id) if user_id is not None else None
    except (jwt.PyJWTError, ValueError):
        return None
