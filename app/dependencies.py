"""
Reusable dependencies, injected with Depends().

Express comparison: auth middleware.
    // Express
    app.get("/profile", authMiddleware, (req, res) => { ... req.user ... });

    # FastAPI
    @router.get("/profile")
    def profile(current_user: User = Depends(get_current_user)): ...

Difference: Express middleware runs for a route group and mutates req.
FastAPI dependencies are declared per-endpoint, return a value the
endpoint receives as a normal parameter, and can depend on each other
(get_current_admin depends on get_current_user). They also show up
in Swagger automatically (the Authorize button comes from oauth2_scheme).
"""

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.auth import decode_access_token
from app.database import get_db
from app.models import User, UserRole

# Tells FastAPI: "the token arrives as  Authorization: Bearer <token>".
# tokenUrl is where Swagger's Authorize button sends username/password
# (form data) to get a token. Our JSON login is POST /api/auth/login;
# /api/auth/token is the same login in form format for Swagger.
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/token")


def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> User:
    """
    Dependency: verify JWT -> load user from DB -> return user.
    Any endpoint that depends on this is automatically protected:
    no token / bad token / inactive user = 401 before your code runs.
    """
    credentials_error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired token. Please login again.",
        headers={"WWW-Authenticate": "Bearer"},
    )

    user_id = decode_access_token(token)
    if user_id is None:
        raise credentials_error

    user = db.get(User, user_id)
    if user is None or not user.is_active:
        raise credentials_error

    return user


def get_current_admin(current_user: User = Depends(get_current_user)) -> User:
    """
    Dependency: logged in AND role == admin, otherwise 403.
    This is authorization (what you may do), built on top of
    authentication (who you are) from get_current_user.
    """
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required.",
        )
    return current_user


def get_current_customer(
    current_user: User = Depends(get_current_user),
) -> User:
    """Dependency: logged in AND role == customer (cart / orders)."""
    if current_user.role != UserRole.CUSTOMER:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only customers can perform this action.",
        )
    return current_user
