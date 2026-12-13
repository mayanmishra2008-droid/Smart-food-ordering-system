"""Admin dashboard routes: overview, FIFO Queue dequeue, orders, food & category CRUD."""

import re

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from backend.auth import require_admin
from backend.database import get_db
from backend.models import Category, FoodItem, Order, Restaurant, User
from backend.routes.order_routes import serialize_full_order
from backend.schemas import (
    CategoryCreateRequest,
    CategoryUpdateRequest,
    FoodCreateRequest,
    FoodUpdateRequest,
    OrderStatusUpdateRequest,
    api_ok,
)
from backend.services.dsa_engine import dsa_engine, serialize_food

router = APIRouter(prefix="/api/admin", tags=["Admin"])


def _slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.strip().lower()).strip("-")
    return slug or "category"


@router.get("/overview")
def admin_overview(
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    total_orders = db.query(func.count(Order.id)).scalar() or 0
    total_revenue = float(db.query(func.coalesce(func.sum(Order.total_amount), 0)).scalar() or 0)
    total_dishes = db.query(func.count(FoodItem.id)).scalar() or 0
    total_restaurants = db.query(func.count(Restaurant.id)).scalar() or 0
    total_categories = db.query(func.count(Category.id)).scalar() or 0
    queue_items = dsa_engine.get_queue_snapshot()

    return api_ok(
        {
            "metrics": {
                "total_orders": total_orders,
                "total_revenue": round(total_revenue, 2),
                "total_dishes": total_dishes,
                "total_restaurants": total_restaurants,
                "total_categories": total_categories,
                "queue_length": len(queue_items),
            },
            "dsa_telemetry": {
                "food_list_size": len(dsa_engine.food_list),
                "food_hashmap_size": len(dsa_engine.food_map),
                "order_hashmap_size": len(dsa_engine.order_map),
                "fifo_queue_size": len(dsa_engine.order_queue),
                "graph_nodes": len(dsa_engine.graph.nodes),
                "graph_edges": len(dsa_engine.graph.get_all_edges()),
            },
        }
    )


@router.get("/orders")
def admin_list_orders(
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    orders = (
        db.query(Order)
        .options(
            joinedload(Order.restaurant),
            joinedload(Order.items),
            joinedload(Order.payment),
            joinedload(Order.delivery),
        )
        .order_by(Order.id.desc())
        .all()
    )
    return api_ok({"orders": [serialize_full_order(o) for o in orders]})


@router.patch("/orders/{order_id}/status")
def admin_update_order_status(
    order_id: int,
    body: OrderStatusUpdateRequest,
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    order = (
        db.query(Order)
        .options(
            joinedload(Order.restaurant),
            joinedload(Order.items),
            joinedload(Order.payment),
            joinedload(Order.delivery),
        )
        .filter(Order.id == order_id)
        .first()
    )
    if not order:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found.")

    order.status = body.status
    if body.status != "Order Placed" and order.queue_position is not None:
        order.queue_position = None
    db.commit()
    db.refresh(order)

    dsa_engine.refresh_orders(db)
    return api_ok({"order": serialize_full_order(order)})


@router.get("/queue")
def admin_get_queue(
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    dsa_engine.refresh_orders(db)
    queue_list = dsa_engine.get_queue_snapshot()
    return api_ok(
        {
            "queue": queue_list,
            "count": len(queue_list),
            "dsa_used": "FIFO LinkedListQueue (Head -> Tail)",
        }
    )


@router.post("/queue/dequeue")
def admin_dequeue_next(
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    dsa_engine.refresh_orders(db)
    next_item = dsa_engine.dequeue_order()
    if not next_item:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Order queue is currently empty.",
        )

    order = (
        db.query(Order)
        .options(
            joinedload(Order.restaurant),
            joinedload(Order.items),
            joinedload(Order.payment),
            joinedload(Order.delivery),
        )
        .filter(Order.id == next_item["id"])
        .first()
    )
    if order:
        order.queue_position = None
        if order.status == "Order Placed":
            order.status = "Confirmed"
        db.commit()
        db.refresh(order)

    dsa_engine.refresh_orders(db)
    return api_ok(
        {
            "processed_order": serialize_full_order(order) if order else next_item,
            "remaining_queue": dsa_engine.get_queue_snapshot(),
            "dsa_used": "FIFO LinkedListQueue.dequeue() O(1)",
        }
    )


@router.get("/foods")
def admin_list_foods(
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    foods = (
        db.query(FoodItem)
        .options(joinedload(FoodItem.restaurant), joinedload(FoodItem.category))
        .order_by(FoodItem.id.desc())
        .all()
    )
    return api_ok({"foods": [serialize_food(f) for f in foods]})


CATEGORY_FALLBACK_IMAGES = {
    "kumaoni": "/assets/images/kumaoni-thali.png",
    "north-indian": "/assets/images/paneer-makhani.png",
    "chinese": "/assets/images/hakka-noodles.png",
    "pizza-burgers": "/assets/images/margherita-pizza.png",
    "desserts": "/assets/images/chocolate-lava-cake.png",
    "beverages": "/assets/images/iced-cold-brew.png",
    "snacks": "/assets/images/punjabi-samosa.png",
    "healthy": "/assets/images/quinoa-bowl.png",
}


@router.post("/foods", status_code=status.HTTP_201_CREATED)
def admin_create_food(
    body: FoodCreateRequest,
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    rest = db.query(Restaurant).filter(Restaurant.id == body.restaurant_id).first()
    cat = db.query(Category).filter(Category.id == body.category_id).first()
    if not rest or not cat:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid restaurant_id or category_id.",
        )

    image_url = body.image_url.strip() or CATEGORY_FALLBACK_IMAGES.get(
        cat.slug, "/assets/images/hero-food.png"
    )
    food = FoodItem(
        restaurant_id=body.restaurant_id,
        category_id=body.category_id,
        name=body.name.strip(),
        description=body.description.strip(),
        price=body.price,
        is_veg=body.is_veg,
        rating=body.rating,
        prep_time_min=body.prep_time_min,
        is_bestseller=body.is_bestseller,
        is_available=body.is_available,
        image_url=image_url,
    )
    db.add(food)
    db.commit()
    db.refresh(food)

    joined = (
        db.query(FoodItem)
        .options(joinedload(FoodItem.restaurant), joinedload(FoodItem.category))
        .filter(FoodItem.id == food.id)
        .first()
    )
    dsa_engine.refresh_catalog(db)
    return api_ok({"food": serialize_food(joined)})


@router.put("/foods/{food_id}")
def admin_update_food(
    food_id: int,
    body: FoodUpdateRequest,
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    food = db.query(FoodItem).filter(FoodItem.id == food_id).first()
    if not food:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Food item not found.")

    updates = body.model_dump(exclude_unset=True)
    if "restaurant_id" in updates:
        if not db.query(Restaurant).filter(Restaurant.id == updates["restaurant_id"]).first():
            raise HTTPException(status_code=400, detail="Invalid restaurant_id.")
    if "category_id" in updates:
        if not db.query(Category).filter(Category.id == updates["category_id"]).first():
            raise HTTPException(status_code=400, detail="Invalid category_id.")

    for key, val in updates.items():
        setattr(food, key, val.strip() if isinstance(val, str) else val)

    db.commit()
    joined = (
        db.query(FoodItem)
        .options(joinedload(FoodItem.restaurant), joinedload(FoodItem.category))
        .filter(FoodItem.id == food.id)
        .first()
    )
    dsa_engine.refresh_catalog(db)
    return api_ok({"food": serialize_food(joined)})


@router.delete("/foods/{food_id}")
def admin_delete_food(
    food_id: int,
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    food = db.query(FoodItem).filter(FoodItem.id == food_id).first()
    if not food:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Food item not found.")

    db.delete(food)
    db.commit()
    dsa_engine.refresh_catalog(db)
    return api_ok({"deleted_id": food_id})


@router.post("/categories", status_code=status.HTTP_201_CREATED)
def admin_create_category(
    body: CategoryCreateRequest,
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    slug = _slugify(body.slug or body.name)
    exists = (
        db.query(Category)
        .filter((Category.name == body.name.strip()) | (Category.slug == slug))
        .first()
    )
    if exists:
        raise HTTPException(status_code=409, detail="Category with this name or slug already exists.")

    cat = Category(
        name=body.name.strip(),
        slug=slug,
        description=body.description.strip(),
        icon_name=body.icon_name.strip() or "utensils",
        display_order=body.display_order,
    )
    db.add(cat)
    db.commit()
    db.refresh(cat)
    return api_ok(
        {
            "category": {
                "id": cat.id,
                "name": cat.name,
                "slug": cat.slug,
                "description": cat.description,
                "icon_name": cat.icon_name,
                "display_order": cat.display_order,
            }
        }
    )


@router.put("/categories/{category_id}")
def admin_update_category(
    category_id: int,
    body: CategoryUpdateRequest,
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    cat = db.query(Category).filter(Category.id == category_id).first()
    if not cat:
        raise HTTPException(status_code=404, detail="Category not found.")

    updates = body.model_dump(exclude_unset=True)
    if "slug" in updates and updates["slug"]:
        updates["slug"] = _slugify(updates["slug"])
    for key, val in updates.items():
        setattr(cat, key, val.strip() if isinstance(val, str) else val)

    db.commit()
    db.refresh(cat)
    dsa_engine.refresh_catalog(db)
    return api_ok(
        {
            "category": {
                "id": cat.id,
                "name": cat.name,
                "slug": cat.slug,
                "description": cat.description,
                "icon_name": cat.icon_name,
                "display_order": cat.display_order,
            }
        }
    )


@router.delete("/categories/{category_id}")
def admin_delete_category(
    category_id: int,
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    cat = db.query(Category).filter(Category.id == category_id).first()
    if not cat:
        raise HTTPException(status_code=404, detail="Category not found.")

    in_use = db.query(FoodItem).filter(FoodItem.category_id == category_id).count()
    if in_use > 0:
        raise HTTPException(
            status_code=409,
            detail=f"Cannot delete category '{cat.name}' because {in_use} dish(es) belong to it.",
        )

    db.delete(cat)
    db.commit()
    return api_ok({"deleted_id": category_id})
