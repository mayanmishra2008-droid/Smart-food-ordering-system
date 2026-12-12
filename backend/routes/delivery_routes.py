"""Delivery graph and Dijkstra shortest-route endpoints."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.data.haldwani_graph import (
    HALDWANI_NODES,
    get_customer_zones,
    get_restaurant_hubs,
)
from backend.database import get_db
from backend.models import Restaurant
from backend.schemas import RouteRequest, api_ok
from backend.services.dsa_engine import dsa_engine

router = APIRouter(prefix="/api/delivery", tags=["Delivery & Routing"])


@router.get("/graph")
def get_graph_data(db: Session = Depends(get_db)):
    restaurants = db.query(Restaurant).filter(Restaurant.is_active.is_(True)).order_by(Restaurant.id.asc()).all()
    return api_ok(
        {
            "center": {"lat": 29.2200, "lon": 79.5150, "city": "Haldwani, Uttarakhand"},
            "nodes": HALDWANI_NODES,
            "edges": dsa_engine.graph.get_all_edges(),
            "customer_zones": get_customer_zones(),
            "restaurant_hubs": get_restaurant_hubs(),
            "restaurants": [
                {
                    "id": r.id,
                    "name": r.name,
                    "graph_node_id": r.graph_node_id,
                    "address": r.address,
                }
                for r in restaurants
            ],
        }
    )


@router.post("/route")
def find_shortest_route(body: RouteRequest, db: Session = Depends(get_db)):
    origin_node = (body.origin_node or "").strip().upper()
    restaurant_name = None

    if body.restaurant_id is not None:
        restaurant = db.query(Restaurant).filter(Restaurant.id == body.restaurant_id).first()
        if not restaurant:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Selected restaurant not found.",
            )
        origin_node = restaurant.graph_node_id
        restaurant_name = restaurant.name

    if not origin_node:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Provide either restaurant_id or origin_node.",
        )

    destination_node = body.destination_node.strip().upper()
    result = dsa_engine.compute_route(origin_node, destination_node)
    if not result:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No valid route found between {origin_node} and {destination_node}.",
        )

    result["restaurant_name"] = restaurant_name or result["origin"]["name"]
    result["dsa_used"] = "Weighted Graph (Adjacency List) + Dijkstra with custom MinHeap O((V+E) log V)"
    return api_ok(result)
