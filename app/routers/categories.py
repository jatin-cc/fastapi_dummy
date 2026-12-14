"""
Category CRUD.
Reads are public (anyone can browse), writes are admin-only.
This public-read / admin-write pattern is the core of RBAC in this project.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_admin
from app.models import Category, Product, User
from app.schemas import (
    CategoryCreate,
    CategoryResponse,
    CategoryUpdate,
    MessageResponse,
)

router = APIRouter(prefix="/api/categories", tags=["Categories"])


def _get_category_or_404(db: Session, category_id: int) -> Category:
    category = db.get(Category, category_id)
    if category is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Category not found."
        )
    return category


@router.post(
    "", response_model=CategoryResponse, status_code=status.HTTP_201_CREATED
)
def create_category(
    payload: CategoryCreate,
    _: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> Category:
    """Admin only: create a category."""
    existing = db.scalar(select(Category).where(Category.name == payload.name))
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Category with this name already exists.",
        )
    category = Category(name=payload.name, description=payload.description)
    db.add(category)
    db.commit()
    db.refresh(category)
    return category


@router.get("", response_model=list[CategoryResponse])
def list_categories(db: Session = Depends(get_db)) -> list[Category]:
    """Public: list all categories."""
    return list(db.scalars(select(Category).order_by(Category.id)).all())


@router.get("/{category_id}", response_model=CategoryResponse)
def get_category(category_id: int, db: Session = Depends(get_db)) -> Category:
    """Public: get one category. `category_id: int` is a path parameter;
    FastAPI validates it is an integer before this code runs
    (GET /api/categories/abc returns 422 automatically)."""
    return _get_category_or_404(db, category_id)


@router.put("/{category_id}", response_model=CategoryResponse)
def update_category(
    category_id: int,
    payload: CategoryUpdate,
    _: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> Category:
    """Admin only: PUT = full replace of the category."""
    category = _get_category_or_404(db, category_id)
    duplicate = db.scalar(
        select(Category).where(
            Category.name == payload.name, Category.id != category_id
        )
    )
    if duplicate is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Category with this name already exists.",
        )
    category.name = payload.name
    category.description = payload.description
    db.commit()
    db.refresh(category)
    return category


@router.delete("/{category_id}", response_model=MessageResponse)
def delete_category(
    category_id: int,
    _: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> MessageResponse:
    """Admin only: delete a category (blocked if products use it)."""
    category = _get_category_or_404(db, category_id)
    product_count = db.scalar(
        select(Product).where(Product.category_id == category_id).limit(1)
    )
    if product_count is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete: products exist in this category. "
            "Move or delete those products first.",
        )
    db.delete(category)
    db.commit()
    return MessageResponse(message="Category deleted successfully.")
