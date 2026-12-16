from app.dependencies import get_current_user
import sqlalchemy
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Product,User,WhishlistItem
from app.schemas import MessageResponse ,ProductResponse


router = APIRouter(prefix="/api/wishlist",tags=['wishlist'])

@router.get("",response_model=list[ProductResponse])
def get_wishlist(
    current_user:User=Depends(get_current_user),
    db:Session=Depends(get_db),

) -> list[Product]:
     items=db.scalars(
        select(WhishlistItem).where(WhishlistItem.user_id == current_user.id)
     ).all()
     return [item.product for item in items]

@router.post(
    "/{product_id}",
    response_model=MessageResponse,
    status_code=status.HTTP_201_CREATED,

)
def add_to_wishlist(
    product_id:int,
    current_user:User=Depends(get_current_user),
    db:Session = Depends(get_db)
) -> MessageResponse:
    if db.get(Product,product_id) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Product not found!"
        )
    existing = db.scalar(
        select(WhishlistItem).where(
            WhishlistItem.user_id == current_user.id,
            WhishlistItem.product_id == product_id
        )
    )
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="product already in wishlist"
        )
    db.add(WhishlistItem(user_id=current_user.id,product_id=product_id))
    db.commit()
    return MessageResponse(message="Added To wishlist")