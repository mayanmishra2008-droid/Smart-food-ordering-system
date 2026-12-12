# SmartBite — Smart Food Ordering and Route Optimization System

A full-stack food ordering and delivery route optimization platform built for **Haldwani, Uttarakhand** as a BCA Data Structures and Algorithms mini project. **FastAPI** serves both the REST API (`/api/*`, `/health`) and the responsive dark-themed **HTML/CSS/JavaScript** frontend from a single origin, backed by **PostgreSQL** (with SQLite support for local development) and **Leaflet + OpenStreetMap**.

---

## Project Structure & Purpose of Important Files

```text
smart-food-ordering/
├── backend/
│   ├── main.py                 # FastAPI app entrypoint, lifespan seeding, error handlers, StaticFiles mount
│   ├── config.py               # Environment variable config & Render postgres:// URL normalization
│   ├── database.py             # SQLAlchemy 2 engine, session factory, and get_db dependency
│   ├── models.py               # SQLAlchemy 2 ORM models for all 9 database tables
│   ├── schemas.py              # Pydantic v2 validation schemas & {success, data, error} response envelopes
│   ├── auth.py                 # Bcrypt password hashing, JWT creation/verification, role dependencies
│   ├── seed.py                 # Idempotent startup seeding (8 categories, 12 Haldwani kitchens, 40 dishes, env admin)
│   ├── algorithms/
│   │   ├── searching.py        # Linear Search O(N) & Binary Search O(log N) (max-price cutoff + ID lookup)
│   │   ├── sorting.py          # Recursive Merge Sort O(N log N)
│   │   ├── queue.py            # FIFO Singly Linked-List Queue (O(1) enqueue / dequeue)
│   │   ├── hash_map.py         # Separate-chaining HashMap with dynamic rehashing (avg O(1) lookup)
│   │   └── graph.py            # Custom MinHeap + WeightedGraph + Dijkstra's shortest path O((V+E) log V)
│   ├── data/
│   │   └── haldwani_graph.py   # 16-node Haldwani road network (R1-R5, J1-J5, C1-C6) with calibrated OSM coords
│   ├── services/
│   │   └── dsa_engine.py       # Runtime DSA engine synchronizing Lists, HashMaps, Merge Sort, Queue & Graph with DB
│   └── routes/
│       ├── auth_routes.py      # /api/auth/register, /api/auth/login, /api/auth/me
│       ├── catalog_routes.py   # /api/categories, /api/restaurants, /api/foods (search/filter/sort)
│       ├── cart_routes.py      # /api/cart endpoints persisted in PostgreSQL
│       ├── order_routes.py     # /api/orders checkout (Dijkstra + Queue enqueue), tracking (HashMap), payments
│       ├── delivery_routes.py  # /api/delivery/graph and /api/delivery/route
│       └── admin_routes.py     # Admin dashboard endpoints: overview, FIFO Queue dequeue, orders, food & category CRUD
├── frontend/
│   ├── index.html              # Home page (hero search, categories, bestsellers, offers, top Haldwani restaurants)
│   ├── menu.html               # Explore Food (category pills, Linear Search, Binary Search slider, Merge Sort)
│   ├── restaurants.html        # Haldwani restaurant directory with Linear Search
│   ├── cart.html               # Shopping Cart (qty +/-, remove, delivery fee, payable total)
│   ├── checkout.html           # Haldwani delivery zone checkout (COD & clearly labeled Simulated Payment)
│   ├── tracking.html           # Order tracking by SB-XXXX (5-step timeline + Dijkstra Leaflet route map)
│   ├── delivery.html           # Interactive Dijkstra Shortest-Route Optimizer on Leaflet + OpenStreetMap
│   ├── login.html              # Customer JWT login
│   ├── register.html           # Customer registration
│   ├── admin.html              # Admin dashboard (FIFO Queue Dequeue, order statuses, dish & category CRUD)
│   ├── css/styles.css          # Dark espresso + orange/amber theme, responsive grid, toasts, map badges
│   ├── js/                     # Modular ES6 client scripts (api.js, common.js, home.js, menu.js, etc.)
│   └── assets/images/          # Local food photography assets (no fragile external hotlinks)
├── database/
│   └── schema.sql              # Raw PostgreSQL 9-table DDL
├── docs/
│   ├── BLUEPRINT.md            # System architecture, pages, APIs, DB schema, and DSA mapping
│   ├── DSA_EXPLANATION.md      # Complexity analysis and live usage of every DSA module
│   ├── API_REFERENCE.md        # REST endpoints & payload formats
│   └── DEPLOYMENT.md           # Step-by-step Render public HTTPS deployment guide
├── tests/
│   ├── test_algorithms.py      # Unit tests for all DSA modules and Haldwani graph connectivity
│   └── test_api.py             # End-to-end FastAPI integration tests
├── render.yaml                 # Render Blueprint (Web Service + Free Managed PostgreSQL)
├── requirements.txt            # Python dependencies
├── .env.example                # Environment variable template
└── .gitignore
```

---

## Run Locally

1. **Create & activate a virtual environment**
   ```bash
   python -m venv .venv
   # Windows PowerShell:
   .\.venv\Scripts\Activate.ps1
   # Linux/macOS:
   source .venv/bin/activate
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure environment variables**
   Copy `.env.example` to `.env` and fill in your values (set `ADMIN_EMAIL` and `ADMIN_PASSWORD` to enable the admin user on startup):
   ```bash
   cp .env.example .env
   ```

4. **Start the application**
   ```bash
   uvicorn backend.main:app --reload --port 8000
   ```
   Open [http://localhost:8000](http://localhost:8000) in your browser. Verify health at [http://localhost:8000/health](http://localhost:8000/health).

---

## Run Tests

```bash
python -m pytest tests -v
```

---

## Deploy Globally (Public HTTPS URL)

See [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) for full step-by-step instructions to deploy onto **Render** using `render.yaml` (single FastAPI web service + Render Managed PostgreSQL).
