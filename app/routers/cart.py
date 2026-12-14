"""
Shopping cart (customer only).

A user's cart = all cart_items rows with their user_id.
Adding a product already in the cart increases its quantity
instead of creating a duplicate row.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_customer
from app.models import CartItem, Product, User
from app.schemas import (
    CartItemCreate,
    CartItemResponse,
    CartItemUpdate,
    CartResponse,
    MessageResponse,
)

router = APIRouter(prefix="/api/cart", tags=["Cart"])


def _build_cart_response(db: Session, user_id: int) -> CartResponse:
    """Load the user's cart items and calculate totals."""
    items = list(
        db.scalars(
            select(CartItem)
            .where(CartItem.user_id == user_id)
            .order_by(CartItem.id)
        ).all()
    )
    response_items = [
        CartItemResponse(
            id=item.id,
            product_id=item.product_id,
            product_name=item.product.name,
            price=item.product.price,
            quantity=item.quantity,
            subtotal=round(item.product.price * item.quantity, 2),
        )
        for item in items
    ]
    return CartResponse(
        items=response_items,
        total_items=sum(i.quantity for i in response_items),
        total_price=round(sum(i.subtotal for i in response_items), 2),
    )


def _check_stock(product: Product, wanted_quantity: int) -> None:
    if wanted_quantity > product.stock:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Only {product.stock} unit(s) of '{product.name}' in stock.",
        )


@router.get("", response_model=CartResponse)
def view_cart(
    current_user: User = Depends(get_current_customer),
    db: Session = Depends(get_db),
) -> CartResponse:
    """View my cart with total price."""
    return _build_cart_response(db, current_user.id)


@router.post(
    "/items", response_model=CartResponse, status_code=status.HTTP_201_CREATED
)
def add_to_cart(
    payload: CartItemCreate,
    current_user: User = Depends(get_current_customer),
    db: Session = Depends(get_db),
) -> CartResponse:
    """Add a product to my cart (merges quantity if already present)."""
    product = db.get(Product, payload.product_id)
    if product is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Product not found."
        )

    existing = db.scalar(
        select(CartItem).where(
            CartItem.user_id == current_user.id,
            CartItem.product_id == payload.product_id,
        )
    )
    new_quantity = payload.quantity + (existing.quantity if existing else 0)
    _check_stock(product, new_quantity)

    if existing is not None:
        existing.quantity = new_quantity
    else:
        db.add(
            CartItem(
                user_id=current_user.id,
                product_id=payload.product_id,
                quantity=payload.quantity,
            )
        )
    db.commit()
    return _build_cart_response(db, current_user.id)


@router.patch("/items/{item_id}", response_model=CartResponse)
def update_cart_item(
    item_id: int,
    payload: CartItemUpdate,
    current_user: User = Depends(get_current_customer),
    db: Session = Depends(get_db),
) -> CartResponse:
    """Change the quantity of one cart item (must be my own item)."""
    item = db.get(CartItem, item_id)
    # Ownership check: another customer's item id must look like "not found",
    # so users cannot probe or modify each other's carts.
    if item is None or item.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Cart item not found."
        )
    _check_stock(item.product, payload.quantity)
    item.quantity = payload.quantity
    db.commit()
    return _build_cart_response(db, current_user.id)


@router.delete("/items/{item_id}", response_model=CartResponse)
def remove_cart_item(
    item_id: int,
    current_user: User = Depends(get_current_customer),
    db: Session = Depends(get_db),
) -> CartResponse:
    """Remove one item from my cart. Returns the updated cart."""
    item = db.get(CartItem, item_id)
    if item is None or item.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Cart item not found."
        )
    db.delete(item)
    db.commit()
    return _build_cart_response(db, current_user.id)


@router.delete("", response_model=MessageResponse)
def clear_cart(
    current_user: User = Depends(get_current_customer),
    db: Session = Depends(get_db),
) -> MessageResponse:
    """Empty my whole cart."""
    items = db.scalars(
        select(CartItem).where(CartItem.user_id == current_user.id)
    ).all()
    for item in items:
        db.delete(item)
    db.commit()
    return MessageResponse(message="Cart cleared.")
