"""Runtime DSA Engine connecting Lists, Search, Merge Sort, Queue, HashMap, and Dijkstra to live DB state."""

from threading import RLock
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session, joinedload

from backend.algorithms.graph import WeightedGraph
from backend.algorithms.hash_map import HashMap
from backend.algorithms.queue import LinkedListQueue
from backend.algorithms.searching import (
    binary_search_by_id,
    binary_search_max_price,
    linear_search_items,
)
from backend.algorithms.sorting import merge_sort
from backend.data.haldwani_graph import build_haldwani_graph
from backend.models import Category, FoodItem, Order, Restaurant


def serialize_food(food: FoodItem) -> Dict[str, Any]:
    """Convert ORM FoodItem (with joined restaurant/category) into a dict."""
    return {
        "id": food.id,
        "restaurant_id": food.restaurant_id,
        "restaurant_name": food.restaurant.name if food.restaurant else "",
        "restaurant_node_id": food.restaurant.graph_node_id if food.restaurant else "R1",
        "category_id": food.category_id,
        "category_name": food.category.name if food.category else "",
        "category_slug": food.category.slug if food.category else "",
        "name": food.name,
        "description": food.description,
        "price": float(food.price),
        "is_veg": bool(food.is_veg),
        "rating": float(food.rating),
        "prep_time_min": int(food.prep_time_min),
        "is_bestseller": bool(food.is_bestseller),
        "is_available": bool(food.is_available),
        "image_url": food.image_url,
    }


def serialize_restaurant(r: Restaurant) -> Dict[str, Any]:
    """Convert ORM Restaurant into a dict."""
    return {
        "id": r.id,
        "name": r.name,
        "cuisine": r.cuisine,
        "description": r.description,
        "address": r.address,
        "phone": r.phone,
        "rating": float(r.rating),
        "prep_time_min": int(r.prep_time_min),
        "graph_node_id": r.graph_node_id,
        "latitude": float(r.latitude),
        "longitude": float(r.longitude),
        "image_url": r.image_url,
        "is_active": bool(r.is_active),
    }


def serialize_order_summary(o: Order) -> Dict[str, Any]:
    """Convert ORM Order into a concise dict stored in HashMap & Queue."""
    return {
        "id": o.id,
        "order_code": o.order_code,
        "restaurant_id": o.restaurant_id,
        "restaurant_name": o.restaurant.name if o.restaurant else "",
        "customer_name": o.customer_name,
        "customer_phone": o.customer_phone,
        "delivery_zone_id": o.delivery_zone_id,
        "status": o.status,
        "total_amount": float(o.total_amount),
        "queue_position": o.queue_position,
        "created_at": o.created_at.isoformat() if o.created_at else None,
    }


class SmartBiteDSAEngine:
    """Singleton-style coordinator that runs our custom DSA modules against DB records."""

    def __init__(self) -> None:
        self._lock = RLock()
        self.graph: WeightedGraph = build_haldwani_graph()
        self.food_list: List[Dict[str, Any]] = []
        self.food_id_sorted: List[Dict[str, Any]] = []
        self.food_price_sorted: List[Dict[str, Any]] = []
        self.food_map: HashMap[int, Dict[str, Any]] = HashMap()
        self.restaurant_list: List[Dict[str, Any]] = []
        self.order_map: HashMap[str, Dict[str, Any]] = HashMap()
        self.order_queue: LinkedListQueue[Dict[str, Any]] = LinkedListQueue()

    def hydrate(self, db: Session) -> None:
        """Load catalog, restaurants, orders, and FIFO queue from database into DSA structures."""
        with self._lock:
            self.refresh_catalog(db)
            self.refresh_orders(db)

    def refresh_catalog(self, db: Session) -> None:
        """Rebuild food lists, Merge-Sorted views, and HashMap from DB."""
        with self._lock:
            foods = (
                db.query(FoodItem)
                .options(joinedload(FoodItem.restaurant), joinedload(FoodItem.category))
                .all()
            )
            self.food_list = [serialize_food(f) for f in foods]
            self.food_id_sorted = merge_sort(self.food_list, key_fn=lambda x: x["id"])
            self.food_price_sorted = merge_sort(self.food_list, key_fn=lambda x: x["price"])

            self.food_map.clear()
            for item in self.food_list:
                self.food_map.put(item["id"], item)

            restaurants = db.query(Restaurant).filter(Restaurant.is_active.is_(True)).all()
            self.restaurant_list = merge_sort(
                [serialize_restaurant(r) for r in restaurants],
                key_fn=lambda r: r["rating"],
                reverse=True,
            )

    def refresh_orders(self, db: Session) -> None:
        """Rebuild order HashMap and FIFO LinkedListQueue from DB."""
        with self._lock:
            orders = (
                db.query(Order)
                .options(joinedload(Order.restaurant))
                .order_by(Order.id.asc())
                .all()
            )
            self.order_map.clear()
            self.order_queue.clear()

            queued = []
            for order in orders:
                summary = serialize_order_summary(order)
                self.order_map.put(order.order_code, summary)
                if order.queue_position is not None:
                    queued.append((order.queue_position, summary))

            queued_sorted = merge_sort(queued, key_fn=lambda pair: pair[0])
            for _, summary in queued_sorted:
                self.order_queue.enqueue(summary)

    def get_food_by_id(self, food_id: int) -> Optional[Dict[str, Any]]:
        """Lookup a food item using O(1) HashMap and verify with O(log N) Binary Search."""
        with self._lock:
            item = self.food_map.get(food_id)
            if item is not None:
                return item
            return binary_search_by_id(self.food_id_sorted, food_id, lambda d: d["id"])

    def search_foods(self, query: str) -> List[Dict[str, Any]]:
        """Text search across dish name, description, category, and restaurant via Linear Search."""
        with self._lock:
            available = [f for f in self.food_list if f["is_available"]]
            return linear_search_items(
                available,
                query,
                lambda f: (f["name"], f["description"], f["category_name"], f["restaurant_name"]),
            )

    def search_restaurants(self, query: str) -> List[Dict[str, Any]]:
        """Text search across Haldwani restaurants via Linear Search."""
        with self._lock:
            return linear_search_items(
                self.restaurant_list,
                query,
                lambda r: (r["name"], r["cuisine"], r["address"]),
            )

    def filter_and_sort_foods(
        self,
        category_slug: Optional[str] = None,
        restaurant_id: Optional[int] = None,
        veg_filter: Optional[str] = None,
        max_price: Optional[float] = None,
        query: Optional[str] = None,
        sort_by: str = "rating_desc",
    ) -> List[Dict[str, Any]]:
        """Pipeline combining Binary Search (max_price), Linear Search (query), and Merge Sort."""
        with self._lock:
            # 1. Start from price-sorted list; apply O(log N) Binary Search if max_price is given
            if max_price is not None:
                working = binary_search_max_price(
                    self.food_price_sorted,
                    float(max_price),
                    lambda f: f["price"],
                )
            else:
                working = list(self.food_list)

            # 2. Availability, category, restaurant, veg filters
            working = [f for f in working if f["is_available"]]
            if category_slug and category_slug.lower() != "all":
                slug_norm = category_slug.strip().lower()
                working = [f for f in working if f["category_slug"].lower() == slug_norm]
            if restaurant_id is not None:
                working = [f for f in working if f["restaurant_id"] == restaurant_id]
            if veg_filter == "veg":
                working = [f for f in working if f["is_veg"]]
            elif veg_filter == "nonveg":
                working = [f for f in working if not f["is_veg"]]

            # 3. Linear search text filter if query is provided
            if query and query.strip():
                working = linear_search_items(
                    working,
                    query,
                    lambda f: (
                        f["name"],
                        f["description"],
                        f["category_name"],
                        f["restaurant_name"],
                    ),
                )

            # 4. Deterministic O(N log N) Merge Sort
            if sort_by == "price_asc":
                return merge_sort(working, key_fn=lambda f: f["price"], reverse=False)
            if sort_by == "price_desc":
                return merge_sort(working, key_fn=lambda f: f["price"], reverse=True)
            if sort_by == "prep_asc":
                return merge_sort(working, key_fn=lambda f: f["prep_time_min"], reverse=False)
            # Default: rating_desc (popular)
            return merge_sort(working, key_fn=lambda f: f["rating"], reverse=True)

    def enqueue_order(self, order: Order) -> None:
        """Register a new order in HashMap and FIFO LinkedListQueue."""
        with self._lock:
            summary = serialize_order_summary(order)
            self.order_map.put(order.order_code, summary)
            self.order_queue.enqueue(summary)

    def dequeue_order(self) -> Optional[Dict[str, Any]]:
        """Dequeue the oldest waiting order from the FIFO LinkedListQueue."""
        with self._lock:
            return self.order_queue.dequeue()

    def get_queue_snapshot(self) -> List[Dict[str, Any]]:
        """Return current FIFO LinkedListQueue items from head to tail."""
        with self._lock:
            return self.order_queue.to_list()

    def lookup_order_code(self, order_code: str) -> Optional[Dict[str, Any]]:
        """O(1) HashMap lookup by order code."""
        with self._lock:
            return self.order_map.get(order_code.strip().upper())

    def compute_route(self, origin_node: str, destination_node: str) -> Optional[Dict[str, Any]]:
        """Compute shortest Haldwani path using WeightedGraph.dijkstra (custom MinHeap)."""
        return self.graph.dijkstra(origin_node, destination_node)


dsa_engine = SmartBiteDSAEngine()
