# SmartBite REST API Reference (`docs/API_REFERENCE.md`)

All endpoints return a consistent JSON envelope:

```json
{
  "success": true,
  "data": {},
  "error": null
}
```

On error (`4xx`/`5xx`):

```json
{
  "success": false,
  "data": null,
  "error": {
    "code": "HTTP_400",
    "message": "Human-readable error detail"
  }
}
```

## Health
- `GET /health` — Checks database connectivity (`SELECT 1`), loaded dish count, and Haldwani graph node count.

## Authentication (`/api/auth`)
- `POST /api/auth/register` — Register customer (`full_name`, `email`, `phone`, `password`). Hashes password with `bcrypt`, returns JWT.
- `POST /api/auth/login` — Authenticate customer or admin, returns JWT.
- `GET /api/auth/me` — Requires Bearer JWT; returns current user profile.

## Catalog (`/api`)
- `GET /api/categories` — List all food categories ordered by `display_order`.
- `GET /api/restaurants?q=&top=` — List/search Haldwani restaurants (`q` runs Linear Search; default sorted by rating via Merge Sort).
- `GET /api/restaurants/{id}` — Restaurant details + menu.
- `GET /api/foods?category=&restaurant_id=&veg=&max_price=&q=&sort=&bestsellers=` — Filter and sort dishes using Binary Search (`max_price`), Linear Search (`q`), and Merge Sort (`price_asc`, `price_desc`, `rating_desc`, `prep_asc`).
- `GET /api/foods/search?q=` — Dedicated Linear Search text query endpoint.
- `GET /api/foods/{id}` — Lookup single dish via HashMap ($O(1)$) + Binary Search fallback.

## Cart (`/api/cart`) — Requires Customer/Admin JWT
- `GET /api/cart` — Get items, subtotal, delivery fee (₹40, free above ₹499), and final payable.
- `POST /api/cart/items` — Add `{ food_item_id, quantity }`.
- `PUT /api/cart/items/{food_item_id}` — Update `{ quantity }` (`0` removes item).
- `DELETE /api/cart/items/{food_item_id}` — Remove item.
- `POST /api/cart/sync` — Merge guest localStorage cart items after login.
- `DELETE /api/cart` — Clear user's cart.

## Orders & Payments (`/api`)
- `POST /api/orders` — Validate items, snapshot prices into `order_items`, run Dijkstra on Haldwani graph, persist `orders` + `payments` + `delivery`, and enqueue into FIFO `LinkedListQueue`.
- `GET /api/orders/my` — Requires JWT; list authenticated user's orders.
- `GET /api/orders/recent-codes` — Public list of latest 5 order codes & statuses.
- `GET /api/orders/{order_code}` — Lookup order via HashMap ($O(1)$) + full timeline & Dijkstra map path.
- `GET /api/payments/{order_code}` — View payment status (`cod` or clearly marked `simulated_online`).

## Delivery & Routing (`/api/delivery`)
- `GET /api/delivery/graph` — Return Haldwani 16 nodes, 27 edges, customer zones, and active restaurants.
- `POST /api/delivery/route` — Compute shortest Haldwani route (`{ restaurant_id | origin_node, destination_node }`) using Dijkstra + custom MinHeap.

## Admin (`/api/admin`) — Requires Admin JWT (`role == "admin"`)
- `GET /api/admin/overview` — Order/revenue/catalog metrics + live DSA telemetry.
- `GET /api/admin/queue` — Inspect FIFO Linked-List Order Queue (head to tail).
- `POST /api/admin/queue/dequeue` — Dequeue oldest order ("Process Next") and transition `Order Placed` → `Confirmed`.
- `GET /api/admin/orders` — List all orders with customer info, items, route, and payment.
- `PATCH /api/admin/orders/{id}/status` — Update order status (`Order Placed`, `Confirmed`, `Preparing`, `Out for Delivery`, `Delivered`).
- `GET /api/admin/foods`, `POST /api/admin/foods`, `PUT /api/admin/foods/{id}`, `DELETE /api/admin/foods/{id}` — Full CRUD on food items.
- `POST /api/admin/categories`, `PUT /api/admin/categories/{id}`, `DELETE /api/admin/categories/{id}` — Full CRUD on categories.
