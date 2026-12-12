"""Public catalog routes: categories, restaurants, foods (Linear/Binary Search + Merge Sort + HashMap)."""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models import Category, Restaurant
from backend.schemas import api_ok
from backend.services.dsa_engine import dsa_engine

router = APIRouter(prefix="/api", tags=["Catalog"])


@router.get("/categories")
def list_categories(db: Session = Depends(get_db)):
    categories = db.query(Category).order_by(Category.display_order.asc(), Category.id.asc()).all()
    data = [
        {
            "id": c.id,
            "name": c.name,
            "slug": c.slug,
            "description": c.description,
            "icon_name": c.icon_name,
            "display_order": c.display_order,
        }
        for c in categories
    ]
    return api_ok({"categories": data})


@router.get("/restaurants")
def list_restaurants(
    q: Optional[str] = Query(None, description="Search restaurants using Linear Search"),
    top: Optional[bool] = Query(False, description="Return top-rated subset"),
    db: Session = Depends(get_db),
):
    if not dsa_engine.restaurant_list:
        dsa_engine.refresh_catalog(db)

    results = dsa_engine.search_restaurants(q or "") if q else list(dsa_engine.restaurant_list)
    if top:
        results = results[:6]

    return api_ok(
        {
            "restaurants": results,
            "count": len(results),
            "dsa_used": "Linear Search O(N)" if q else "Merge Sort O(N log N) by rating",
        }
    )


@router.get("/restaurants/{restaurant_id}")
def get_restaurant(restaurant_id: int, db: Session = Depends(get_db)):
    restaurant = db.query(Restaurant).filter(Restaurant.id == restaurant_id).first()
    if not restaurant:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Restaurant not found.")

    if not dsa_engine.food_list:
        dsa_engine.refresh_catalog(db)

    menu = dsa_engine.filter_and_sort_foods(restaurant_id=restaurant_id, sort_by="rating_desc")
    return api_ok(
        {
            "restaurant": {
                "id": restaurant.id,
                "name": restaurant.name,
                "cuisine": restaurant.cuisine,
                "description": restaurant.description,
                "address": restaurant.address,
                "phone": restaurant.phone,
                "rating": float(restaurant.rating),
                "prep_time_min": restaurant.prep_time_min,
                "graph_node_id": restaurant.graph_node_id,
                "latitude": float(restaurant.latitude),
                "longitude": float(restaurant.longitude),
                "image_url": restaurant.image_url,
            },
            "menu": menu,
        }
    )


@router.get("/foods/search")
def search_foods(
    q: str = Query("", description="Dish or restaurant text query"),
    db: Session = Depends(get_db),
):
    if not dsa_engine.food_list:
        dsa_engine.refresh_catalog(db)
    matches = dsa_engine.search_foods(q)
    return api_ok(
        {
            "foods": matches,
            "count": len(matches),
            "dsa_used": "Linear Search O(N) over List",
        }
    )


@router.get("/foods")
def list_foods(
    category: Optional[str] = Query(None),
    restaurant_id: Optional[int] = Query(None),
    veg: Optional[str] = Query(None, pattern="^(all|veg|nonveg)$"),
    max_price: Optional[float] = Query(None, gt=0),
    q: Optional[str] = Query(None),
    sort: str = Query("rating_desc", pattern="^(price_asc|price_desc|rating_desc|prep_asc)$"),
    bestsellers: Optional[bool] = Query(False),
    db: Session = Depends(get_db),
):
    if not dsa_engine.food_list:
        dsa_engine.refresh_catalog(db)

    foods = dsa_engine.filter_and_sort_foods(
        category_slug=category,
        restaurant_id=restaurant_id,
        veg_filter=veg,
        max_price=max_price,
        query=q,
        sort_by=sort,
    )
    if bestsellers:
        foods = [f for f in foods if f["is_bestseller"]][:8]

    dsa_notes = ["List storage"]
    if max_price is not None:
        dsa_notes.append("Binary Search O(log N) max-price cutoff")
    if q:
        dsa_notes.append("Linear Search O(N) text filter")
    dsa_notes.append(f"Merge Sort O(N log N) [{sort}]")

    return api_ok(
        {
            "foods": foods,
            "count": len(foods),
            "dsa_used": " + ".join(dsa_notes),
        }
    )


@router.get("/foods/{food_id}")
def get_food(food_id: int, db: Session = Depends(get_db)):
    if not dsa_engine.food_list:
        dsa_engine.refresh_catalog(db)
    food = dsa_engine.get_food_by_id(food_id)
    if not food:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Food item not found.")
    return api_ok(
        {
            "food": food,
            "dsa_used": "HashMap O(1) lookup + Binary Search O(log N) fallback",
        }
    )
