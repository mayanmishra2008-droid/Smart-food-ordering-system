"""Pydantic v2 schemas and structured API response helpers."""

import re
from typing import Any, List, Literal, Optional

from pydantic import BaseModel, Field, field_validator


ORDER_STATUSES = (
    "Order Placed",
    "Confirmed",
    "Preparing",
    "Out for Delivery",
    "Delivered",
)


def api_ok(data: Any) -> dict:
    """Standard success envelope."""
    return {"success": True, "data": data, "error": None}


def api_err(code: str, message: str) -> dict:
    """Standard error envelope."""
    return {"success": False, "data": None, "error": {"code": code, "message": message}}


# --- Auth Schemas ---
class RegisterRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=120)
    email: str = Field(..., min_length=5, max_length=160)
    phone: str = Field(..., min_length=10, max_length=20)
    password: str = Field(..., min_length=6, max_length=128)

    @field_validator("email")
    @classmethod
    def validate_email(cls, v: str) -> str:
        cleaned = v.strip().lower()
        if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", cleaned):
            raise ValueError("Please enter a valid email address")
        return cleaned

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, v: str) -> str:
        digits = re.sub(r"\D", "", v)
        if len(digits) < 10 or len(digits) > 13:
            raise ValueError("Phone number must contain 10 to 13 digits")
        return v.strip()


class LoginRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=160)
    password: str = Field(..., min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, v: str) -> str:
        return v.strip().lower()


# --- Cart Schemas ---
class CartAddRequest(BaseModel):
    food_item_id: int = Field(..., gt=0)
    quantity: int = Field(1, ge=1, le=50)


class CartUpdateRequest(BaseModel):
    quantity: int = Field(..., ge=0, le=50)


class CartSyncItem(BaseModel):
    food_item_id: int = Field(..., gt=0)
    quantity: int = Field(..., ge=1, le=50)


class CartSyncRequest(BaseModel):
    items: List[CartSyncItem] = Field(default_factory=list)


# --- Order & Checkout Schemas ---
class CheckoutItemInput(BaseModel):
    food_item_id: int = Field(..., gt=0)
    quantity: int = Field(..., ge=1, le=50)


class OrderCreateRequest(BaseModel):
    customer_name: str = Field(..., min_length=2, max_length=120)
    customer_phone: str = Field(..., min_length=10, max_length=25)
    delivery_zone_id: str = Field(..., min_length=2, max_length=10)
    delivery_address: str = Field(..., min_length=5, max_length=500)
    instructions: str = Field("", max_length=400)
    payment_method: Literal["cod", "simulated_online"] = "cod"
    items: Optional[List[CheckoutItemInput]] = None


class OrderStatusUpdateRequest(BaseModel):
    status: Literal[
        "Order Placed",
        "Confirmed",
        "Preparing",
        "Out for Delivery",
        "Delivered",
    ]


# --- Delivery Route Optimizer Schemas ---
class RouteRequest(BaseModel):
    restaurant_id: Optional[int] = Field(None, gt=0)
    origin_node: Optional[str] = Field(None, min_length=2, max_length=10)
    destination_node: str = Field(..., min_length=2, max_length=10)


# --- Admin Food & Category Schemas ---
class FoodCreateRequest(BaseModel):
    restaurant_id: int = Field(..., gt=0)
    category_id: int = Field(..., gt=0)
    name: str = Field(..., min_length=2, max_length=150)
    description: str = Field("", max_length=1000)
    price: float = Field(..., gt=0, le=50000)
    is_veg: bool = True
    rating: float = Field(4.5, ge=1.0, le=5.0)
    prep_time_min: int = Field(15, ge=5, le=120)
    is_bestseller: bool = False
    is_available: bool = True
    image_url: str = Field("", max_length=500)


class FoodUpdateRequest(BaseModel):
    restaurant_id: Optional[int] = Field(None, gt=0)
    category_id: Optional[int] = Field(None, gt=0)
    name: Optional[str] = Field(None, min_length=2, max_length=150)
    description: Optional[str] = Field(None, max_length=1000)
    price: Optional[float] = Field(None, gt=0, le=50000)
    is_veg: Optional[bool] = None
    rating: Optional[float] = Field(None, ge=1.0, le=5.0)
    prep_time_min: Optional[int] = Field(None, ge=5, le=120)
    is_bestseller: Optional[bool] = None
    is_available: Optional[bool] = None
    image_url: Optional[str] = Field(None, max_length=500)


class CategoryCreateRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=80)
    slug: Optional[str] = Field(None, min_length=2, max_length=80)
    description: str = Field("", max_length=255)
    icon_name: str = Field("utensils", max_length=50)
    display_order: int = Field(0, ge=0, le=1000)


class CategoryUpdateRequest(BaseModel):
    name: Optional[str] = Field(None, min_length=2, max_length=80)
    slug: Optional[str] = Field(None, min_length=2, max_length=80)
    description: Optional[str] = Field(None, max_length=255)
    icon_name: Optional[str] = Field(None, max_length=50)
    display_order: Optional[int] = Field(None, ge=0, le=1000)
