"""
Auth + user endpoints.

APIRouter is FastAPI's version of express.Router():
    const router = express.Router();
    router.post("/register", handler);
    app.use("/api/auth", router);      // in server.js

    router = APIRouter(prefix="/api/auth", tags=["Auth"])
    @router.post("/register")          # full path: POST /api/auth/register
    app.include_router(router)         # in main.py
"""

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import create_access_token, hash_password, verify_password
from app.database import get_db
from app.dependencies import get_current_admin, get_current_user
from app.models import User, UserRole
from app.schemas import (
    MessageResponse,
    TokenResponse,
    UserAdminUpdate,
    UserLogin,
    UserRegister,
    UserResponse,
    UserUpdateProfile,
)

auth_router = APIRouter(prefix="/api/auth", tags=["Auth"])
users_router = APIRouter(prefix="/api/users", tags=["Users (Admin)"])


def _authenticate(db: Session, email: str, password: str) -> User:
    """Shared login check used by both JSON login and Swagger form login."""
    user = db.scalar(select(User).where(User.email == email.lower()))
    # Same error for "email not found" and "wrong password":
    # never tell an attacker which one was wrong.
    if user is None or not verify_password(password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account is deactivated. Contact admin.",
        )
    return user


@auth_router.post(
    "/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED
)
def register(payload: UserRegister, db: Session = Depends(get_db)) -> User:
    """Create a customer account. Password is hashed before saving."""
    email = payload.email.lower()
    existing = db.scalar(select(User).where(User.email == email))
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already registered. Please login.",
        )

    user = User(
        name=payload.name,
        email=email,
        hashed_password=hash_password(payload.password),
        role=UserRole.CUSTOMER,  # never trust a role sent by the client
    )
    
    db.add(user)  # stage the insert
    db.commit()  # actually save it
    db.refresh(user)  # reload so id / created_at are filled in
    return user


@auth_router.post("/login", response_model=TokenResponse)
def login(payload: UserLogin, db: Session = Depends(get_db)) -> TokenResponse:
    """JSON login: {email, password} -> {access_token, token_type, user}."""
    user = _authenticate(db, payload.email, payload.password)
    return TokenResponse(
        access_token=create_access_token(user.id),
        user=UserResponse.model_validate(user),
    )


@auth_router.post("/token", response_model=TokenResponse)
def login_for_swagger(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
) -> TokenResponse:
    """
    Same login, but form-encoded (username + password).
    This exists so Swagger UI's Authorize button works:
    put your email in the "username" field there.
    """
    user = _authenticate(db, form_data.username, form_data.password)
    return TokenResponse(
        access_token=create_access_token(user.id),
        user=UserResponse.model_validate(user),
    )


@auth_router.get("/me", response_model=UserResponse)
def get_my_profile(current_user: User = Depends(get_current_user)) -> User:
    """Protected: returns the logged-in user (from the JWT)."""
    return current_user


@auth_router.put("/me", response_model=UserResponse)
def update_my_profile(
    payload: UserUpdateProfile,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> User:
    """PUT = full update of the editable profile fields (name + email)."""
    email = payload.email.lower()
    if email != current_user.email:
        taken = db.scalar(select(User).where(User.email == email))
        if taken is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Email already used by another account.",
            )
    current_user.name = payload.name
    current_user.email = email
    db.commit()
    db.refresh(current_user)
    return current_user


# ------------------------------------------------------------ admin user APIs


@users_router.get("", response_model=list[UserResponse])
def list_users(
    _: User = Depends(get_current_admin), db: Session = Depends(get_db)
) -> list[User]:
    """Admin only: list all users."""
    return list(db.scalars(select(User).order_by(User.id)).all())


@users_router.get("/{user_id}", response_model=UserResponse)
def get_user(
    user_id: int,
    _: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> User:
    """Admin only: get one user by id (path parameter)."""
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="User not found."
        )
    return user


@users_router.put("/{user_id}", response_model=UserResponse)
def update_user(
    user_id: int,
    payload: UserAdminUpdate,
    _: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> User:
    """Admin only: change a user's role and/or active status."""
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="User not found."
        )
    # exclude_unset=True -> only fields the client actually sent.
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(user, field, value)
    db.commit()
    db.refresh(user)
    return user


@users_router.delete("/{user_id}", response_model=MessageResponse)
def delete_user(
    user_id: int,
    admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> MessageResponse:
    """Admin only: delete a user (admin cannot delete themselves)."""
    if user_id == admin.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You cannot delete your own account.",
        )
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="User not found."
        )
    db.delete(user)
    db.commit()
    return MessageResponse(message="User deleted successfully.")
