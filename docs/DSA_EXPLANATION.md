# Data Structures and Algorithms in SmartBite (`docs/DSA_EXPLANATION.md`)

Every required Data Structure and Algorithm is implemented from scratch inside `backend/algorithms/` and executed live inside the application's API routes and user workflows.

---

## 1. Lists (Dynamic Arrays)
- **Where implemented:** `backend/services/dsa_engine.py`, `backend/routes/cart_routes.py`
- **How used:** Stores the active catalog of 40 Haldwani dishes (`food_list`), the 12 restaurants (`restaurant_list`), and user shopping cart line items.
- **Complexity:** Indexed read $O(1)$, append $O(1)$ amortized, traversal $O(N)$.

---

## 2. Linear Search
- **Where implemented:** `linear_search_items()` in `backend/algorithms/searching.py`
- **API Endpoints:** `GET /api/foods/search?q=...`, `GET /api/foods?q=...`, `GET /api/restaurants?q=...`
- **How used:** Scans dish names, descriptions, categories, and restaurant names sequentially (token-based case-insensitive substring matching) because text queries can match arbitrary substrings inside unsorted fields.
- **Complexity:** Time $O(N \cdot L)$ where $L$ is average text length; Space $O(N)$ for matches.

---

## 3. Binary Search
- **Where implemented:** `binary_search_max_price()` and `binary_search_by_id()` in `backend/algorithms/searching.py`
- **API Endpoints:** `GET /api/foods?max_price=...`, `GET /api/foods/{id}`
- **How used:**
  - `food_price_sorted` is kept sorted by ascending price via Merge Sort. When the user drags the **Max Price Slider** on Explore Food, `binary_search_max_price()` locates the upper-bound index in $O(\log N)$ and slices all dishes with `price <= max_price`.
  - `binary_search_by_id()` performs $O(\log N)$ lookup on `food_id_sorted` as an exact-ID search path.
- **Complexity:** Time $O(\log N)$; Space $O(1)$ auxiliary.

---

## 4. Merge Sort
- **Where implemented:** `merge_sort()` in `backend/algorithms/sorting.py` (recursive divide-and-conquer without built-in `sort()`/`sorted()`)
- **API Endpoints:** `GET /api/foods?sort=price_asc|price_desc|rating_desc|prep_asc`, `GET /api/restaurants`
- **How used:** Sorts menu dishes deterministically and stably by price (low-to-high, high-to-low), rating, or preparation time, and pre-sorts `food_price_sorted` / `food_id_sorted` for Binary Search.
- **Complexity:** Worst, Average, Best Time $O(N \log N)$; Space $O(N)$.

---

## 5. Queue (FIFO Linked List)
- **Where implemented:** `QueueNode` and `LinkedListQueue` in `backend/algorithms/queue.py`
- **API Endpoints:** `POST /api/orders` (automatic `enqueue`), `GET /api/admin/queue`, `POST /api/admin/queue/dequeue` ("Process Next")
- **How used:** Maintains `head` and `tail` pointers for incoming customer orders. New orders placed at Checkout enqueue at the tail in $O(1)$ time, and Admin clicks **Process Next (Dequeue)** to pop the oldest waiting order from the head in $O(1)$ time and transition it to `Confirmed`. Synchronized with the PostgreSQL `orders.queue_position` column so queue order survives server restarts.
- **Complexity:** `enqueue` $O(1)$, `dequeue` $O(1)$, `peek` $O(1)$, snapshot traversal $O(N)$.

---

## 6. Hash Maps (Separate-Chaining Hash Table)
- **Where implemented:** `HashMap` in `backend/algorithms/hash_map.py` (custom bucket array with separate chaining and automatic rehashing at load factor $> 0.75$)
- **API Endpoints:** `GET /api/foods/{id}`, `GET /api/orders/{order_code}`
- **How used:**
  - `food_map` indexes dishes by integer `food_id` for instant $O(1)$ average lookup.
  - `order_map` indexes orders by `order_code` (e.g., `SB-1001`) for instant $O(1)$ tracking lookup.
- **Complexity:** Average `put`/`get`/`delete` $O(1)$; Worst-case $O(N)$ on hash collisions.

---

## 7. Weighted Graph + Dijkstra's Algorithm (Custom MinHeap)
- **Where implemented:** `MinHeap` and `WeightedGraph` in `backend/algorithms/graph.py`, instantiated with Haldwani geography in `backend/data/haldwani_graph.py`
- **API Endpoints:** `GET /api/delivery/graph`, `POST /api/delivery/route`, `POST /api/orders`
- **How used:**
  - Models Haldwani, Uttarakhand as a 16-vertex, 27-edge undirected weighted graph (`R1`–`R5` restaurant hubs, `J1`–`J5` traffic junctions, `C1`–`C6` customer delivery zones including Kusumkhera, Lamachaur, Bhotia Parao, Mukhani, Kathgodam Colony, and Subhash Nagar) with Haversine-calibrated road distances in kilometers.
  - Custom binary `MinHeap` (implemented without Python's `heapq`) extracts the closest unvisited node in $O(\log V)$.
  - At Checkout and in Smart Delivery, Dijkstra computes the shortest path, road-segment distances, total distance (km), and ETA (minutes), persists the route into the `delivery` table, and draws it on a Leaflet + OpenStreetMap map.
- **Complexity:** Time $O((V + E) \log V)$; Space $O(V + E)$.
