"""
Pydantic v2 schemas: request validation + response shapes.

Express comparison: Joi / Zod schemas.
    const productSchema = Joi.object({ name: Joi.string().required(), ... });

Two kinds of schema:
    - *Create / *Update  -> what the client SENDS (request body).
    - *Response          -> what the API RETURNS. Notice UserResponse
                            has NO password field, so a hash can never
                            leak in a response, even by accident.

model_config = ConfigDict(from_attributes=True) lets Pydantic read
values from SQLAlchemy objects (product.name) instead of only dicts.
In Pydantic v1 this was called `orm_mode = True`.
"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.models import OrderStatus, UserRole

# ---------------------------------------------------------------- users / auth


class UserRegister(BaseModel):
    """POST /api/auth/register body. Role is NOT accepted from the client:
    everyone registers as customer. Admins are created by seed/admin only,
    otherwise anyone could register themselves as admin."""

    name: str = Field(min_length=2, max_length=100, examples=["Jatin Raval"])
    email: EmailStr = Field(examples=["jatin@example.com"])
    password: str = Field(min_length=6, max_length=100, examples=["secret123"])


class UserLogin(BaseModel):
    """POST /api/auth/login body (JSON)."""

    email: EmailStr
    password: str


class UserUpdateProfile(BaseModel):
    """PUT /api/auth/me body (full update of editable profile fields)."""

    name: str = Field(min_length=2, max_length=100)
    email: EmailStr


class UserAdminUpdate(BaseModel):
    """PUT /api/users/{id} body (admin only): role + active flag."""

    role: UserRole | None = None
    is_active: bool | None = None


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: EmailStr
    role: UserRole
    is_active: bool
    created_at: datetime


class TokenResponse(BaseModel):
    """Returned by login. Send it back as: Authorization: Bearer <token>"""

    access_token: str
    token_type: str = "bearer"
    user: UserResponse


# ------------------------------------------------------------------ categories


class CategoryCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100, examples=["Electronics"])
    description: str | None = Field(default=None, max_length=1000)


class CategoryUpdate(BaseModel):
    """PUT body: all fields required (full replace)."""

    name: str = Field(min_length=2, max_length=100)
    description: str | None = Field(default=None, max_length=1000)


class CategoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: str | None
    created_at: datetime


# -------------------------------------------------------------------- products


class ProductCreate(BaseModel):
    name: str = Field(min_length=2, max_length=200, examples=["Cotton T-Shirt"])
    description: str | None = Field(default=None, max_length=2000)
    price: float = Field(gt=0, examples=[499.0])  # gt=0 means price must be > 0
    stock: int = Field(default=0, ge=0)  # ge=0 means stock cannot be negative
    category_id: int


class ProductUpdate(BaseModel):
    """PUT body: full replace, every field required."""

    name: str = Field(min_length=2, max_length=200)
    description: str | None = Field(default=None, max_length=2000)
    price: float = Field(gt=0)
    stock: int = Field(ge=0)
    category_id: int


class ProductPatch(BaseModel):
    """PATCH body: partial update, every field optional.
    Only fields the client actually sends are changed
    (see exclude_unset=True in the router)."""

    name: str | None = Field(default=None, min_length=2, max_length=200)
    description: str | None = Field(default=None, max_length=2000)
    price: float | None = Field(default=None, gt=0)
    stock: int | None = Field(default=None, ge=0)
    category_id: int | None = None


class ProductResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: str | None
    price: float
    stock: int
    image_url: str | None
    category_id: int
    created_at: datetime


class ProductListResponse(BaseModel):
    """Paginated product list: the items plus pagination metadata."""

    items: list[ProductResponse]
    total: int
    page: int
    limit: int
    total_pages: int


# ------------------------------------------------------------------------ cart


class CartItemCreate(BaseModel):
    product_id: int
    quantity: int = Field(default=1, ge=1)


class CartItemUpdate(BaseModel):
    quantity: int = Field(ge=1)


class CartItemResponse(BaseModel):
    """Built manually in the router (joins product name/price in)."""

    id: int
    product_id: int
    product_name: str
    price: float
    quantity: int
    subtotal: float


class CartResponse(BaseModel):
    items: list[CartItemResponse]
    total_items: int
    total_price: float


# ---------------------------------------------------------------------- orders


class OrderItemResponse(BaseModel):
    id: int
    product_id: int
    product_name: str
    quantity: int
    price_at_purchase: float
    subtotal: float


class OrderResponse(BaseModel):
    id: int
    user_id: int
    total_amount: float
    status: OrderStatus
    created_at: datetime
    items: list[OrderItemResponse]


class OrderStatusUpdate(BaseModel):
    """PATCH /api/admin/orders/{id}/status body."""

    status: OrderStatus


# --------------------------------------------------------------------- generic


class MessageResponse(BaseModel):
    message: str
