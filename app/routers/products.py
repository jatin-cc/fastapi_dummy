"""
Product CRUD + search/filter/sort/pagination + image upload.

Query parameters demo (all combinable):
    GET /api/products?page=1&limit=10
    GET /api/products?search=shirt
    GET /api/products?category_id=2
    GET /api/products?min_price=100&max_price=1000
    GET /api/products?sort_by=price&order=asc
    GET /api/products?search=shirt&category_id=2&sort_by=price&order=desc&page=1&limit=5

Express comparison: req.query.search etc., validated by hand.
FastAPI: declare parameters with types + Query(...) validation,
and invalid values (page=0, limit=abc) return 422 automatically.
"""

import math
import uuid
from pathlib import Path
from typing import Literal

from fastapi import (
    APIRouter,
    Depends,
    File,
    HTTPException,
    Query,
    UploadFile,
    status,
)
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_admin
from app.models import Category, Product, User
from app.schemas import (
    MessageResponse,
    ProductCreate,
    ProductListResponse,
    ProductPatch,
    ProductResponse,
    ProductUpdate,
)

router = APIRouter(prefix="/api/products", tags=["Products"])

UPLOAD_DIR = Path("uploads")
MAX_IMAGE_SIZE = 2 * 1024 * 1024  # 2 MB
ALLOWED_IMAGE_TYPES = {
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
    "image/gif": ".gif",
}


def _get_product_or_404(db: Session, product_id: int) -> Product:
    product = db.get(Product, product_id)
    if product is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Product not found."
        )
    return product


def _check_category_exists(db: Session, category_id: int) -> None:
    if db.get(Category, category_id) is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Category {category_id} does not exist.",
        )


@router.post(
    "", response_model=ProductResponse, status_code=status.HTTP_201_CREATED
)
def create_product(
    payload: ProductCreate,
    _: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> Product:
    """Admin only: create a product."""
    _check_category_exists(db, payload.category_id)
    product = Product(**payload.model_dump())
    db.add(product)
    db.commit()
    db.refresh(product)
    return product


@router.get("", response_model=ProductListResponse)
def list_products(
    db: Session = Depends(get_db),
    page: int = Query(default=1, ge=1, description="Page number, starts at 1"),
    limit: int = Query(default=10, ge=1, le=100, description="Items per page"),
    search: str | None = Query(default=None, description="Search in name/description"),
    category_id: int | None = Query(default=None),
    min_price: float | None = Query(default=None, ge=0),
    max_price: float | None = Query(default=None, ge=0),
    sort_by: Literal["price", "name", "created_at"] = Query(default="created_at"),
    order: Literal["asc", "desc"] = Query(default="desc"),
) -> ProductListResponse:
    """
    Public: paginated product list with search, filters and sorting.
    The SQLAlchemy query is built step by step: start with SELECT,
    add a WHERE for each filter that was provided, then ORDER BY,
    then LIMIT/OFFSET for pagination.
    """
    if min_price is not None and max_price is not None and min_price > max_price:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="min_price cannot be greater than max_price.",
        )

    query = select(Product)

    if search:
        pattern = f"%{search}%"
        query = query.where(
            or_(
                Product.name.ilike(pattern),
                Product.description.ilike(pattern),
            )
        )
    if category_id is not None:
        query = query.where(Product.category_id == category_id)
    if min_price is not None:
        query = query.where(Product.price >= min_price)
    if max_price is not None:
        query = query.where(Product.price <= max_price)

    # Total matching rows (before pagination) for total_pages.
    total = db.scalar(
        select(func.count()).select_from(query.subquery())
    ) or 0

    sort_column = {
        "price": Product.price,
        "name": Product.name,
        "created_at": Product.created_at,
    }[sort_by]
    query = query.order_by(
        sort_column.asc() if order == "asc" else sort_column.desc()
    )

    # Pagination: page 1 -> skip 0, page 2 -> skip `limit`, etc.
    offset = (page - 1) * limit
    products = list(db.scalars(query.offset(offset).limit(limit)).all())

    return ProductListResponse(
        items=[ProductResponse.model_validate(p) for p in products],
        total=total,
        page=page,
        limit=limit,
        total_pages=math.ceil(total / limit) if total else 0,
    )


@router.get("/{product_id}", response_model=ProductResponse)
def get_product(product_id: int, db: Session = Depends(get_db)) -> Product:
    """Public: product details by id."""
    return _get_product_or_404(db, product_id)


@router.put("/{product_id}", response_model=ProductResponse)
def replace_product(
    product_id: int,
    payload: ProductUpdate,
    _: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> Product:
    """Admin only: PUT = full replace. Client must send every field."""
    product = _get_product_or_404(db, product_id)
    _check_category_exists(db, payload.category_id)
    for field, value in payload.model_dump().items():
        setattr(product, field, value)
    db.commit()
    db.refresh(product)
    return product


@router.patch("/{product_id}", response_model=ProductResponse)
def patch_product(
    product_id: int,
    payload: ProductPatch,
    _: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> Product:
    """
    Admin only: PATCH = partial update.
    Send only what changes, e.g. {"price": 399}.
    exclude_unset=True is the key: it returns only fields the
    client actually sent, so other columns stay untouched.
    """
    product = _get_product_or_404(db, product_id)
    updates = payload.model_dump(exclude_unset=True)
    if "category_id" in updates and updates["category_id"] is not None:
        _check_category_exists(db, updates["category_id"])
    for field, value in updates.items():
        setattr(product, field, value)
    db.commit()
    db.refresh(product)
    return product


@router.delete("/{product_id}", response_model=MessageResponse)
def delete_product(
    product_id: int,
    _: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> MessageResponse:
    """Admin only: delete a product (and its uploaded image file)."""
    product = _get_product_or_404(db, product_id)
    if product.image_url:
        image_path = Path(product.image_url.lstrip("/"))
        image_path.unlink(missing_ok=True)
    db.delete(product)
    db.commit()
    return MessageResponse(message="Product deleted successfully.")


@router.post("/{product_id}/image", response_model=ProductResponse)
async def upload_product_image(
    product_id: int,
    file: UploadFile = File(..., description="Product image (jpg/png/webp/gif, max 2 MB)"),
    _: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> Product:
    """
    Admin only: upload a product image, saved locally in uploads/.

    Express comparison: multer middleware + req.file.
    FastAPI: UploadFile parameter (needs python-multipart installed).
    This endpoint is `async def` because reading the uploaded file
    is I/O we can await:  content = await file.read()
    """
    product = _get_product_or_404(db, product_id)

    # 1. Validate file type (by content type sent by the client).
    extension = ALLOWED_IMAGE_TYPES.get(file.content_type or "")
    if extension is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only jpg, png, webp or gif images are allowed.",
        )

    # 2. Read + validate size.
    content = await file.read()
    if len(content) > MAX_IMAGE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Image too large. Maximum size is 2 MB.",
        )
    if len(content) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty.",
        )

    # 3. Save with a random unique name (never trust the client's filename:
    #    it could collide or contain path tricks like ../../).
    UPLOAD_DIR.mkdir(exist_ok=True)
    filename = f"product_{product_id}_{uuid.uuid4().hex}{extension}"
    (UPLOAD_DIR / filename).write_bytes(content)

    # 4. Remove the old image file if there was one, then save the new path.
    if product.image_url:
        Path(product.image_url.lstrip("/")).unlink(missing_ok=True)
    product.image_url = f"/uploads/{filename}"
    db.commit()
    db.refresh(product)
    return product
