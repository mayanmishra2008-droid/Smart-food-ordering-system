"""Authenticated shopping cart routes persisted in PostgreSQL cart table."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from backend.auth import get_current_user
from backend.config import get_settings
from backend.database import get_db
from backend.models import CartItem, FoodItem, User
from backend.schemas import CartAddRequest, CartSyncRequest, CartUpdateRequest, api_ok

router = APIRouter(prefix="/api/cart", tags=["Cart"])


def _build_cart_response(db: Session, user_id: int) -> dict:
    settings = get_settings()
    rows = (
        db.query(CartItem)
        .options(joinedload(CartItem.food_item).joinedload(FoodItem.restaurant))
        .filter(CartItem.user_id == user_id)
        .order_by(CartItem.id.asc())
        .all()
    )

    items = []
    subtotal = 0.0
    total_count = 0
    for row in rows:
        food = row.food_item
        if not food or not food.is_available:
            continue
        unit_price = float(food.price)
        line_total = round(unit_price * row.quantity, 2)
        subtotal += line_total
        total_count += row.quantity
        items.append(
            {
                "id": row.id,
                "food_item_id": food.id,
                "name": food.name,
                "restaurant_id": food.restaurant_id,
                "restaurant_name": food.restaurant.name if food.restaurant else "",
                "price": unit_price,
                "quantity": row.quantity,
                "line_total": line_total,
                "is_veg": bool(food.is_veg),
                "image_url": food.image_url,
            }
        )

    subtotal = round(subtotal, 2)
    delivery_fee = (
        0.0
        if subtotal == 0 or subtotal >= settings.free_delivery_threshold
        else settings.delivery_fee
    )
    final_payable = round(subtotal + delivery_fee, 2)

    return {
        "items": items,
        "item_count": total_count,
        "subtotal": subtotal,
        "delivery_fee": delivery_fee,
        "free_delivery_threshold": settings.free_delivery_threshold,
        "final_payable": final_payable,
    }


@router.get("")
def get_cart(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return api_ok(_build_cart_response(db, current_user.id))


@router.post("/items")
def add_to_cart(
    body: CartAddRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    food = db.query(FoodItem).filter(FoodItem.id == body.food_item_id, FoodItem.is_available.is_(True)).first()
    if not food:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Food item unavailable.")

    existing = (
        db.query(CartItem)
        .filter(CartItem.user_id == current_user.id, CartItem.food_item_id == body.food_item_id)
        .first()
    )
    if existing:
        existing.quantity = min(50, existing.quantity + body.quantity)
    else:
        db.add(
            CartItem(
                user_id=current_user.id,
                food_item_id=body.food_item_id,
                quantity=body.quantity,
            )
        )
    db.commit()
    return api_ok(_build_cart_response(db, current_user.id))


@router.put("/items/{food_item_id}")
def update_cart_item(
    food_item_id: int,
    body: CartUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    existing = (
        db.query(CartItem)
        .filter(CartItem.user_id == current_user.id, CartItem.food_item_id == food_item_id)
        .first()
    )
    if not existing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Item not in cart.")

    if body.quantity == 0:
        db.delete(existing)
    else:
        existing.quantity = body.quantity
    db.commit()
    return api_ok(_build_cart_response(db, current_user.id))


@router.delete("/items/{food_item_id}")
def remove_cart_item(
    food_item_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    existing = (
        db.query(CartItem)
        .filter(CartItem.user_id == current_user.id, CartItem.food_item_id == food_item_id)
        .first()
    )
    if existing:
        db.delete(existing)
        db.commit()
    return api_ok(_build_cart_response(db, current_user.id))


@router.post("/sync")
def sync_guest_cart(
    body: CartSyncRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    for entry in body.items:
        food = (
            db.query(FoodItem)
            .filter(FoodItem.id == entry.food_item_id, FoodItem.is_available.is_(True))
            .first()
        )
        if not food:
            continue
        existing = (
            db.query(CartItem)
            .filter(
                CartItem.user_id == current_user.id,
                CartItem.food_item_id == entry.food_item_id,
            )
            .first()
        )
        if existing:
            existing.quantity = min(50, max(existing.quantity, entry.quantity))
        else:
            db.add(
                CartItem(
                    user_id=current_user.id,
                    food_item_id=entry.food_item_id,
                    quantity=entry.quantity,
                )
            )
    db.commit()
    return api_ok(_build_cart_response(db, current_user.id))


@router.delete("")
def clear_cart(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    db.query(CartItem).filter(CartItem.user_id == current_user.id).delete()
    db.commit()
    return api_ok(_build_cart_response(db, current_user.id))
