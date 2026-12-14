"""
Orders (customer) + order management (admin).

Place order flow:
    1. Read the customer's cart. Empty cart -> 400.
    2. Check stock for every item.
    3. Create order + order_items (price snapshot per item).
    4. Decrease product stock.
    5. Clear the cart.
    All in ONE database transaction: commit at the end saves everything,
    any error before commit + rollback leaves the database untouched.
    (Like a Sequelize transaction.)
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_admin, get_current_customer
from app.models import CartItem, Order, OrderItem, OrderStatus, User
from app.schemas import OrderItemResponse, OrderResponse, OrderStatusUpdate

router = APIRouter(prefix="/api/orders", tags=["Orders"])
admin_router = APIRouter(prefix="/api/admin/orders", tags=["Admin Orders"])


def _to_order_response(order: Order) -> OrderResponse:
    return OrderResponse(
        id=order.id,
        user_id=order.user_id,
        total_amount=order.total_amount,
        status=order.status,
        created_at=order.created_at,
        items=[
            OrderItemResponse(
                id=item.id,
                product_id=item.product_id,
                product_name=item.product.name if item.product else "Deleted product",
                quantity=item.quantity,
                price_at_purchase=item.price_at_purchase,
                subtotal=round(item.price_at_purchase * item.quantity, 2),
            )
            for item in order.items
        ],
    )


@router.post("", response_model=OrderResponse, status_code=status.HTTP_201_CREATED)
def place_order(
    current_user: User = Depends(get_current_customer),
    db: Session = Depends(get_db),
) -> OrderResponse:
    """Place an order from my current cart. No payment gateway (learning)."""
    cart_items = list(
        db.scalars(
            select(CartItem).where(CartItem.user_id == current_user.id)
        ).all()
    )
    if not cart_items:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Your cart is empty. Add products before placing an order.",
        )

    # Validate stock for everything BEFORE changing anything.
    for item in cart_items:
        if item.quantity > item.product.stock:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Only {item.product.stock} unit(s) of "
                f"'{item.product.name}' in stock.",
            )

    total = round(
        sum(item.product.price * item.quantity for item in cart_items), 2
    )
    order = Order(
        user_id=current_user.id,
        total_amount=total,
        status=OrderStatus.PENDING,
    )
    db.add(order)
    db.flush()  # assigns order.id without committing yet

    for item in cart_items:
        db.add(
            OrderItem(
                order_id=order.id,
                product_id=item.product_id,
                quantity=item.quantity,
                price_at_purchase=item.product.price,  # price snapshot
            )
        )
        item.product.stock -= item.quantity  # decrease stock
        db.delete(item)  # clear this cart row

    db.commit()  # one commit: order + items + stock + cart clearing
    db.refresh(order)
    return _to_order_response(order)


@router.get("", response_model=list[OrderResponse])
def my_orders(
    current_user: User = Depends(get_current_customer),
    db: Session = Depends(get_db),
) -> list[OrderResponse]:
    """My orders, newest first."""
    orders = db.scalars(
        select(Order)
        .where(Order.user_id == current_user.id)
        .order_by(Order.id.desc())
    ).all()
    return [_to_order_response(order) for order in orders]


@router.get("/{order_id}", response_model=OrderResponse)
def my_order_details(
    order_id: int,
    current_user: User = Depends(get_current_customer),
    db: Session = Depends(get_db),
) -> OrderResponse:
    """Details of one of MY orders (other customers' orders = 404)."""
    order = db.get(Order, order_id)
    if order is None or order.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Order not found."
        )
    return _to_order_response(order)


# ------------------------------------------------------------------ admin APIs


@admin_router.get("", response_model=list[OrderResponse])
def all_orders(
    _: User = Depends(get_current_admin), db: Session = Depends(get_db)
) -> list[OrderResponse]:
    """Admin only: all orders from all customers, newest first."""
    orders = db.scalars(select(Order).order_by(Order.id.desc())).all()
    return [_to_order_response(order) for order in orders]


@admin_router.get("/{order_id}", response_model=OrderResponse)
def admin_order_details(
    order_id: int,
    _: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> OrderResponse:
    """Admin only: details of any order."""
    order = db.get(Order, order_id)
    if order is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Order not found."
        )
    return _to_order_response(order)


@admin_router.patch("/{order_id}/status", response_model=OrderResponse)
def update_order_status(
    order_id: int,
    payload: OrderStatusUpdate,
    _: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> OrderResponse:
    """
    Admin only: move an order through its lifecycle:
    pending -> confirmed -> shipped -> delivered (or cancelled).
    Cancelling returns the items to stock (once).
    """
    order = db.get(Order, order_id)
    if order is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Order not found."
        )

    if order.status == OrderStatus.DELIVERED and payload.status != OrderStatus.DELIVERED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A delivered order cannot change status.",
        )

    # Restock only on the transition INTO cancelled, not repeatedly.
    if (
        payload.status == OrderStatus.CANCELLED
        and order.status != OrderStatus.CANCELLED
    ):
        for item in order.items:
            if item.product is not None:
                item.product.stock += item.quantity

    order.status = payload.status
    db.commit()
    db.refresh(order)
    return _to_order_response(order)
