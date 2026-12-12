"""Order checkout, tracking (HashMap lookup), and payment inspection routes."""

import json
import uuid
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from backend.auth import get_current_user, get_optional_user
from backend.config import get_settings
from backend.data.haldwani_graph import get_customer_zones
from backend.database import get_db
from backend.models import (
    CartItem,
    Delivery,
    FoodItem,
    Order,
    OrderItem,
    Payment,
    Restaurant,
    User,
)
from backend.schemas import OrderCreateRequest, api_ok
from backend.services.dsa_engine import dsa_engine

router = APIRouter(prefix="/api", tags=["Orders & Payments"])


def serialize_full_order(order: Order) -> dict:
    route_data = {}
    if order.delivery and order.delivery.route_path_json:
        try:
            route_data = json.loads(order.delivery.route_path_json)
        except json.JSONDecodeError:
            route_data = {}

    return {
        "id": order.id,
        "order_code": order.order_code,
        "user_id": order.user_id,
        "restaurant_id": order.restaurant_id,
        "restaurant_name": order.restaurant.name if order.restaurant else "",
        "restaurant_address": order.restaurant.address if order.restaurant else "",
        "customer_name": order.customer_name,
        "customer_phone": order.customer_phone,
        "delivery_zone_id": order.delivery_zone_id,
        "delivery_address": order.delivery_address,
        "instructions": order.instructions,
        "status": order.status,
        "subtotal": float(order.subtotal),
        "delivery_fee": float(order.delivery_fee),
        "total_amount": float(order.total_amount),
        "queue_position": order.queue_position,
        "created_at": order.created_at.isoformat() if order.created_at else None,
        "updated_at": order.updated_at.isoformat() if order.updated_at else None,
        "items": [
            {
                "id": item.id,
                "food_item_id": item.food_item_id,
                "name": item.food_name_snapshot,
                "unit_price": float(item.unit_price_snapshot),
                "quantity": item.quantity,
                "line_total": float(item.line_total),
            }
            for item in order.items
        ],
        "payment": (
            {
                "method": order.payment.method,
                "status": order.payment.status,
                "amount": float(order.payment.amount),
                "transaction_ref": order.payment.transaction_ref,
                "is_simulated": order.payment.method == "simulated_online",
            }
            if order.payment
            else None
        ),
        "delivery": (
            {
                "origin_node": order.delivery.origin_node,
                "destination_node": order.delivery.destination_node,
                "distance_km": float(order.delivery.distance_km),
                "eta_minutes": order.delivery.eta_minutes,
                "path_ids": route_data.get("path_ids", []),
                "path": route_data.get("path", []),
                "segments": route_data.get("segments", []),
            }
            if order.delivery
            else None
        ),
    }


def _generate_order_code(db: Session) -> str:
    max_id = db.query(func.max(Order.id)).scalar() or 0
    return f"SB-{1001 + max_id}"


@router.post("/orders", status_code=status.HTTP_201_CREATED)
def create_order(
    body: OrderCreateRequest,
    current_user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    settings = get_settings()
    valid_zone_ids = {z["id"] for z in get_customer_zones()}
    zone_id = body.delivery_zone_id.strip().upper()
    if zone_id not in valid_zone_ids:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid Haldwani delivery zone '{zone_id}'.",
        )

    # Resolve items from payload or authenticated user's DB cart
    resolved_pairs: List[tuple[FoodItem, int]] = []
    if body.items:
        for req_item in body.items:
            food = (
                db.query(FoodItem)
                .options(joinedload(FoodItem.restaurant))
                .filter(FoodItem.id == req_item.food_item_id, FoodItem.is_available.is_(True))
                .first()
            )
            if not food:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Food item ID {req_item.food_item_id} is unavailable.",
                )
            resolved_pairs.append((food, req_item.quantity))
    elif current_user:
        cart_rows = (
            db.query(CartItem)
            .options(joinedload(CartItem.food_item).joinedload(FoodItem.restaurant))
            .filter(CartItem.user_id == current_user.id)
            .all()
        )
        for row in cart_rows:
            if row.food_item and row.food_item.is_available:
                resolved_pairs.append((row.food_item, row.quantity))

    if not resolved_pairs:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Your cart is empty. Add at least one dish before checking out.",
        )

    # Use primary restaurant (first item's restaurant) as route origin
    primary_restaurant: Restaurant = resolved_pairs[0][0].restaurant
    route = dsa_engine.compute_route(primary_restaurant.graph_node_id, zone_id)
    if not route:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not compute Haldwani delivery route.",
        )

    subtotal = round(sum(float(food.price) * qty for food, qty in resolved_pairs), 2)
    delivery_fee = 0.0 if subtotal >= settings.free_delivery_threshold else settings.delivery_fee
    total_amount = round(subtotal + delivery_fee, 2)

    max_q = db.query(func.max(Order.queue_position)).scalar() or 0
    next_q_pos = max_q + 1
    order_code = _generate_order_code(db)

    order = Order(
        order_code=order_code,
        user_id=current_user.id if current_user else None,
        restaurant_id=primary_restaurant.id,
        customer_name=body.customer_name.strip(),
        customer_phone=body.customer_phone.strip(),
        delivery_zone_id=zone_id,
        delivery_address=body.delivery_address.strip(),
        instructions=body.instructions.strip(),
        status="Order Placed",
        subtotal=subtotal,
        delivery_fee=delivery_fee,
        total_amount=total_amount,
        queue_position=next_q_pos,
    )
    db.add(order)
    db.flush()

    for food, qty in resolved_pairs:
        unit_price = float(food.price)
        db.add(
            OrderItem(
                order_id=order.id,
                food_item_id=food.id,
                food_name_snapshot=food.name,
                unit_price_snapshot=unit_price,
                quantity=qty,
                line_total=round(unit_price * qty, 2),
            )
        )

    pay_status = "simulated_paid" if body.payment_method == "simulated_online" else "pending"
    tx_ref = f"SIM-{uuid.uuid4().hex[:10].upper()}" if body.payment_method == "simulated_online" else ""
    db.add(
        Payment(
            order_id=order.id,
            method=body.payment_method,
            status=pay_status,
            amount=total_amount,
            transaction_ref=tx_ref,
        )
    )

    db.add(
        Delivery(
            order_id=order.id,
            origin_node=primary_restaurant.graph_node_id,
            destination_node=zone_id,
            route_path_json=json.dumps(
                {
                    "path_ids": route["path_ids"],
                    "path": route["path"],
                    "segments": route["segments"],
                }
            ),
            distance_km=route["total_distance_km"],
            eta_minutes=route["eta_minutes"],
        )
    )

    if current_user:
        db.query(CartItem).filter(CartItem.user_id == current_user.id).delete()

    db.commit()

    full_order = (
        db.query(Order)
        .options(
            joinedload(Order.restaurant),
            joinedload(Order.items),
            joinedload(Order.payment),
            joinedload(Order.delivery),
        )
        .filter(Order.id == order.id)
        .first()
    )
    dsa_engine.enqueue_order(full_order)

    return api_ok(
        {
            "order": serialize_full_order(full_order),
            "dsa_used": "FIFO LinkedListQueue (Enqueued) + Dijkstra (Shortest Route) + HashMap (Order Indexed)",
        }
    )


@router.get("/orders/my")
def my_orders(
    current_user: User = Depends(get_current_user),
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
        .filter(Order.user_id == current_user.id)
        .order_by(Order.id.desc())
        .all()
    )
    return api_ok({"orders": [serialize_full_order(o) for o in orders]})


@router.get("/orders/recent-codes")
def recent_order_codes(db: Session = Depends(get_db)):
    """Return latest 5 public order codes (no PII) for quick Track Order testing."""
    rows = db.query(Order.order_code, Order.status).order_by(Order.id.desc()).limit(5).all()
    return api_ok(
        {
            "recent": [{"order_code": r[0], "status": r[1]} for r in rows],
        }
    )


@router.get("/orders/{order_code}")
def track_order(order_code: str, db: Session = Depends(get_db)):
    code = order_code.strip().upper()
    # O(1) HashMap lookup first
    hm_hit = dsa_engine.lookup_order_code(code)

    order = (
        db.query(Order)
        .options(
            joinedload(Order.restaurant),
            joinedload(Order.items),
            joinedload(Order.payment),
            joinedload(Order.delivery),
        )
        .filter(Order.order_code == code)
        .first()
    )
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Order '{code}' was not found.",
        )

    if not hm_hit:
        dsa_engine.refresh_orders(db)

    return api_ok(
        {
            "order": serialize_full_order(order),
            "dsa_used": "HashMap O(1) order lookup + Dijkstra saved delivery path",
        }
    )


@router.get("/payments/{order_code}")
def get_payment(order_code: str, db: Session = Depends(get_db)):
    code = order_code.strip().upper()
    order = (
        db.query(Order)
        .options(joinedload(Order.payment))
        .filter(Order.order_code == code)
        .first()
    )
    if not order or not order.payment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Payment record not found.")

    return api_ok(
        {
            "order_code": order.order_code,
            "method": order.payment.method,
            "status": order.payment.status,
            "amount": float(order.payment.amount),
            "transaction_ref": order.payment.transaction_ref,
            "is_simulated": order.payment.method == "simulated_online",
        }
    )
