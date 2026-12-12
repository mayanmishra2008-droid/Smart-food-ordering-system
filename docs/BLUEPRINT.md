# SmartBite — Smart Food Ordering and Route Optimization System
## Architecture Blueprint (`docs/BLUEPRINT.md`)

**Project Name:** Smart Food Ordering and Route Optimization System  
**Brand Name (UI Logo):** SmartBite  
**Location Context:** Haldwani, Uttarakhand, India (approx. `29.22° N, 79.51° E`)  
**Stack:** HTML5 / CSS3 / Vanilla JavaScript (Frontend) + Python FastAPI + SQLAlchemy 2 + Pydantic v2 (Backend) + PostgreSQL (Production) / SQLite (Local test fallback when `DATABASE_URL` points to SQLite) + Leaflet & OpenStreetMap (Maps)  
**Deployment Target:** Render (Single Web Service serving both FastAPI API and static `frontend/` + Render Managed PostgreSQL)

---

## 1. Visual Design & Strict Scope

### Visual Theme (aligned with reference video)
- **Palette:** Dark warm near-black/espresso backgrounds (`#0b0907`, `#14100d`), elevated rounded glass cards (`#1c1612`) with subtle warm borders (`rgba(255, 255, 255, 0.08)`), warm amber/orange primary accent (`#f97316` → `#f59e0b`), gold highlights (`#fbbf24`), crisp white/cream text (`#faf5f0`), muted warm-gray secondary text (`#a89f96`), veg green (`#22c55e`), non-veg crimson (`#ef4444`).
- **Typography:** `Outfit` and `Poppins` via Google Fonts with `system-ui, sans-serif` fallbacks.
- **Atmosphere:** Subtle floating glowing particles in the background, smooth card hover elevations, toast notifications (bottom-right), currency in Indian Rupees (`₹`), responsive layout across desktop, tablet, and mobile.
- **Navigation Bar:**
  `SmartBite` logo | `Home` | `Explore Food` | `Restaurants` | `Track Order` | `Smart Delivery` | `Admin` | `Cart [badge]` | `Login / Sign Up` (switches to `User Name` + `Logout` when authenticated).

### Strict Scope Guardrails
Only features specified in the requirements are implemented:
- **Included:** Home, Explore Food (Menu), Restaurants directory, Cart, Checkout (COD & clearly labeled Simulated Payment), Track Order (5-step timeline + Dijkstra map), Smart Delivery (Dijkstra Route Optimizer on Leaflet/OSM), Login/Register (JWT + bcrypt), Admin Dashboard (CRUD food/categories, view orders, update status, FIFO Linked List order queue with Dequeue "Process Next"), DSA explanation notes, Render deployment.
- **Excluded (explicitly omitted):** Wishlist, discount coupons, light/dark theme toggle, priority-tier delivery, and delivery-animation simulation.

---

## 2. Frontend Pages (`frontend/`)

| Page | File | Purpose & Key Interactions |
| :--- | :--- | :--- |
| **Home** | `frontend/index.html` | Hero ("Delicious Food, Delivered the Smart Way!") with working search redirecting to `menu.html?q=...`, 8 Category tiles, Bestselling dishes with Add-to-Cart / quantity stepper, Today's Offers (display-only cards, no coupon logic), Top-Rated Haldwani Restaurants with "View Menu" links, Footer. |
| **Explore Food (Menu)** | `frontend/menu.html` | Category pills, text search box (Linear Search API), restaurant dropdown, All / Veg / Non-Veg toggle, Max-Price slider (Binary Search API), Sort dropdown (`price_asc`, `price_desc`, `rating_desc`, `prep_asc` via Merge Sort API), live `"Showing N dishes"` counter, dish cards with Add-to-Cart / `- qty +` stepper, "DSA used here" badge. |
| **Restaurants** | `frontend/restaurants.html` | Full directory of 12 Haldwani restaurants with linear text search, cuisine tags, rating, prep time, Haldwani address/hub node, and "View Menu" link to `menu.html?restaurant_id=...`. |
| **Shopping Cart** | `frontend/cart.html` | Item list with quantity `+`/`-`, remove item, subtotal, configurable delivery fee (₹40, FREE above ₹499), final payable, "Proceed to Checkout". Syncs with PostgreSQL `/api/cart` when logged in (or localStorage pre-login, auto-synced on auth). |
| **Checkout** | `frontend/checkout.html` | Customer name, phone, Haldwani Delivery Zone selector (`C1`–`C6`), full street address, delivery instructions, live order summary, Payment Method (**Cash on Delivery** or **Simulated Online Payment — Demo Only**). Submits `POST /api/orders`, computes Dijkstra route, enqueues order in FIFO Linked List, redirects to `tracking.html`. |
| **Track Order** | `frontend/tracking.html` | Search by Order ID (e.g., `SB-1001`), recent order quick-select chips, 5-step status timeline (`Order Placed` → `Confirmed` → `Preparing` → `Out for Delivery` → `Delivered`), ordered items snapshot, Dijkstra distance (km) & ETA (min), and highlighted route on Leaflet + OpenStreetMap. |
| **Smart Delivery** | `frontend/delivery.html` | Choose Restaurant (`R1`–`R5` hub mapping) and Haldwani Customer Zone (`C1`–`C6`), click "Find Shortest Route" → calls `/api/delivery/route` (Dijkstra + custom MinHeap), draws all Haldwani road edges + highlighted shortest route polyline on Leaflet + OSM, shows road-edge breakdown, total km, ETA, and "DSA used here" note. |
| **Login** | `frontend/login.html` | Email + password JWT login form with validation, error toasts, redirect to previous page or home; merges guest cart into DB cart on login. |
| **Register** | `frontend/register.html` | Full name, email, phone, password registration form with validation; stores bcrypt-hashed password via `/api/auth/register` and logs user in. |
| **Admin Dashboard** | `frontend/admin.html` | Protected by `role === "admin"` JWT check (shows Admin Login form if unauthorized; zero hardcoded credentials). Tabs/sections: (1) Overview Stats & DSA Panel, (2) **Live FIFO Order Queue** with "Process Next (Dequeue)" button, (3) All Orders table with customer info & status updater, (4) Food Items CRUD, (5) Categories CRUD. |

---

## 3. Database Design (`database/schema.sql` — 9 Tables)

All 9 required tables using PostgreSQL syntax (and SQLAlchemy 2 ORM models compatible with both PostgreSQL and SQLite for local unit testing):

1. **`users`**: `id`, `full_name`, `email` (unique), `phone`, `password_hash` (bcrypt), `role` (`customer` | `admin`), `created_at`.
2. **`categories`**: `id`, `name` (unique), `slug` (unique), `description`, `icon_name`, `display_order`.
3. **`restaurants`**: `id`, `name`, `cuisine`, `description`, `address`, `phone`, `rating`, `prep_time_min`, `graph_node_id` (`R1`–`R5`), `latitude`, `longitude`, `image_url`, `is_active`.
4. **`food_items`**: `id`, `restaurant_id` (FK → `restaurants`), `category_id` (FK → `categories`), `name`, `description`, `price` (Numeric(10,2)), `is_veg` (Boolean), `rating`, `prep_time_min`, `is_bestseller` (Boolean), `is_available` (Boolean), `image_url`, `created_at`.
5. **`cart`**: `id`, `user_id` (FK → `users`), `food_item_id` (FK → `food_items`), `quantity`, `updated_at`, unique `(user_id, food_item_id)`.
6. **`orders`**: `id`, `order_code` (unique, e.g. `SB-1001`), `user_id` (nullable FK → `users`), `restaurant_id` (FK → `restaurants`), `customer_name`, `customer_phone`, `delivery_zone_id` (`C1`–`C6`), `delivery_address`, `instructions`, `status` (`Order Placed`, `Confirmed`, `Preparing`, `Out for Delivery`, `Delivered`), `subtotal`, `delivery_fee`, `total_amount`, `queue_position` (nullable int for persisted FIFO queue tracking), `created_at`, `updated_at`.
7. **`order_items`**: `id`, `order_id` (FK → `orders`), `food_item_id` (nullable FK → `food_items` on delete set null), `food_name_snapshot`, `unit_price_snapshot`, `quantity`, `line_total`.
8. **`payments`**: `id`, `order_id` (unique FK → `orders`), `method` (`cod` | `simulated_online`), `status` (`pending` | `simulated_paid`), `amount`, `transaction_ref`, `created_at`.
9. **`delivery`**: `id`, `order_id` (unique FK → `orders`), `origin_node`, `destination_node`, `route_path_json` (JSON list of node IDs & step details), `distance_km`, `eta_minutes`, `created_at`.

---

## 4. API Endpoints (`backend/routes/`)

All API responses use a consistent structured envelope:
```json
{
  "success": true,
  "data": { ... },
  "error": null
}
```
And on error:
```json
{
  "success": false,
  "data": null,
  "error": { "code": "...", "message": "..." }
}
```

| Group | Method & Path | Auth | Purpose & DSA Used |
| :--- | :--- | :--- | :--- |
| **Health** | `GET /health` | Public | DB connectivity check & service status |
| **Auth** | `POST /api/auth/register` | Public | Register customer (bcrypt + JWT) |
| | `POST /api/auth/login` | Public | Login customer/admin (bcrypt verify + JWT) |
| | `GET /api/auth/me` | JWT | Current authenticated user profile |
| **Categories** | `GET /api/categories` | Public | List all categories ordered by `display_order` |
| **Restaurants** | `GET /api/restaurants` | Public | List/search restaurants (`?q=` uses **Linear Search**; `?top=true`) |
| | `GET /api/restaurants/{id}` | Public | Restaurant detail + menu |
| **Foods** | `GET /api/foods` | Public | List foods with filters (`category`, `restaurant_id`, `veg`, `max_price` via **Binary Search**, `sort` via **Merge Sort**) |
| | `GET /api/foods/search` | Public | Text search across dish name/desc/restaurant via **Linear Search** |
| | `GET /api/foods/{id}` | Public | Lookup food by ID via **Hash Map** (and **Binary Search** on ID-sorted list) |
| **Cart** | `GET /api/cart` | JWT | Get user's cart list + subtotal, delivery fee, payable |
| | `POST /api/cart/items` | JWT | Add item or increment quantity |
| | `PUT /api/cart/items/{food_id}` | JWT | Update item quantity (`0` removes) |
| | `DELETE /api/cart/items/{food_id}` | JWT | Remove item from cart |
| | `POST /api/cart/sync` | JWT | Merge guest cart items after login |
| | `DELETE /api/cart` | JWT | Clear cart |
| **Orders** | `POST /api/orders` | Optional JWT | Validate items, snapshot prices, run **Dijkstra** route, **Enqueue** in FIFO Linked List, create `Orders`, `Order_Items`, `Payments`, `Delivery` |
| | `GET /api/orders/my` | JWT | List logged-in user's orders |
| | `GET /api/orders/{order_code}` | Public | Track order by `SB-XXXX` (**Hash Map** O(1) lookup + DB details) |
| **Payments** | `GET /api/payments/{order_code}` | Public/JWT | View payment record (`cod` / `simulated_online`) |
| **Delivery** | `GET /api/delivery/graph` | Public | Return Haldwani nodes (`R1`–`R5`, `J1`–`J5`, `C1`–`C6`) & weighted edges |
| | `POST /api/delivery/route` | Public | Compute shortest path via **Weighted Graph + Dijkstra (MinHeap)** |
| **Admin** | `GET /api/admin/overview` | Admin JWT | Dashboard stats + DSA telemetry |
| | `GET /api/admin/orders` | Admin JWT | List all orders with customer, items, delivery & payment |
| | `PATCH /api/admin/orders/{id}/status` | Admin JWT | Update order status (`Order Placed` .. `Delivered`) |
| | `GET /api/admin/queue` | Admin JWT | Inspect **FIFO Linked List** order queue |
| | `POST /api/admin/queue/dequeue` | Admin JWT | **Dequeue** front order ("Process Next") & advance status to `Confirmed` |
| | `POST /api/admin/foods` | Admin JWT | Create food item (refreshes DSA structures) |
| | `PUT /api/admin/foods/{id}` | Admin JWT | Edit food item |
| | `DELETE /api/admin/foods/{id}` | Admin JWT | Delete food item |
| | `POST /api/admin/categories` | Admin JWT | Create category |
| | `PUT /api/admin/categories/{id}` | Admin JWT | Edit category |
| | `DELETE /api/admin/categories/{id}` | Admin JWT | Delete category |

---

## 5. Haldwani Weighted Road Graph (`backend/data/haldwani_graph.py`)

Coordinates verified against OpenStreetMap around Haldwani (`29.22° N, 79.51° E`):
- **5 Restaurant Hubs:** `R1` Tikonia (`29.2271, 79.5309`), `R2` Mukhani (`29.2183, 79.5130`), `R3` Heera Nagar (`29.2139, 79.5190`), `R4` Kathgodam (`29.2680, 79.5450`), `R5` Rampur Road (`29.2035, 79.5110`).
- **5 Road Junctions:** `J1` Kaladhungi Chauraha (`29.2185, 79.5100`), `J2` Canal Crossing (`29.2365, 79.5280`), `J3` Unchapul Crossing (`29.2259, 79.4974`), `J4` Mandi Crossing (`29.2085, 79.5235`), `J5` Kumaon Colony Junction (`29.2225, 79.5165`).
- **6 Customer Zones:** `C1` Kusumkhera (`29.2199, 79.5000`), `C2` Lamachaur (`29.2230, 79.4311`), `C3` Bhotia Parao (`29.2250, 79.5180`), `C4` Mukhani Residential (`29.2155, 79.5085`), `C5` Kathgodam Residential (`29.2620, 79.5415`), `C6` Subhash Nagar / City Center (`29.2195, 79.5255`).
- Edge weights represent realistic road distances in **km** computed from Haversine × road factor (1.25×), bidirectional across 23 connected road segments.

---

## 6. DSA Mapping (Where Every Concept Runs in Production)

| Data Structure / Algorithm | Implementation Module | Complexity | Live Application Usage |
| :--- | :--- | :--- | :--- |
| **Lists (Dynamic Arrays)** | `backend/algorithms/structures.py` & routes | Access $O(1)$, Append $O(1)$ | Holding menu catalog items, cart line items, and restaurant lists during filtering/sorting. |
| **Linear Search** | `backend/algorithms/searching.py` | $O(N)$ | Text search across dish names, descriptions, and restaurant names (`GET /api/foods/search`, `GET /api/restaurants?q=`). |
| **Binary Search** | `backend/algorithms/searching.py` | $O(\log N)$ | Upper-bound max-price filtering on the Merge-Sorted price list (`GET /api/foods?max_price=...`) and ID lookup on ID-sorted items. |
| **Merge Sort** | `backend/algorithms/sorting.py` | $O(N \log N)$ | Stable sorting of menu items by `price_asc`, `price_desc`, `rating_desc`, or `prep_asc` (`GET /api/foods?sort=...`). |
| **Queue (FIFO Linked List)** | `backend/algorithms/queue.py` | Enqueue $O(1)$, Dequeue $O(1)$ | Incoming customer orders enqueued automatically at Checkout (`POST /api/orders`) and dequeued by Admin via "Process Next" (`POST /api/admin/queue/dequeue`), synchronized with DB `queue_position`. |
| **Hash Maps (Chaining Hash Table)** | `backend/algorithms/hash_map.py` | Avg $O(1)$ lookup/insert | Fast food lookup by `food_id` and order lookup by `order_code` (`SB-XXXX`) in `GET /api/foods/{id}` and `GET /api/orders/{order_code}`. |
| **Weighted Graph + Dijkstra + Custom MinHeap** | `backend/algorithms/graph.py` | $O((V + E) \log V)$ | Computes shortest delivery path, total km, and ETA between restaurant hub and Haldwani customer zone (`POST /api/delivery/route` and `POST /api/orders`), stored in `delivery` table and drawn on Leaflet map. |
