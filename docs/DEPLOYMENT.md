# Global HTTPS Deployment Guide (Render)

This guide explains how to deploy **SmartBite — Smart Food Ordering and Route Optimization System** to a public HTTPS URL on **Render** using the single-service architecture (`FastAPI` serving both `/api/*` and `frontend/` static files) paired with Render Managed PostgreSQL.

---

## 1. Prerequisites

- A [GitHub](https://github.com/) account
- A [Render](https://render.com/) account

---

## 2. Step-by-Step Deployment

### Step 1: Push the Repository to GitHub
From inside the `smart-food-ordering` folder:

```bash
git init
git add .
git commit -m "Initial SmartBite Smart Food Ordering and Route Optimization System"
git branch -M main
git remote add origin https://github.com/<your-username>/smart-food-ordering.git
git push -u origin main
```

> Make sure `.env` and `*.db` remain excluded by `.gitignore`. Never commit secrets or admin credentials.

### Step 2: Connect the Repo & Apply the Render Blueprint
1. Log in to your **Render Dashboard**.
2. Click **New +** → **Blueprint**.
3. Connect your GitHub account and select the `smart-food-ordering` repository.
4. Render automatically detects `render.yaml`, which provisions:
   - `smartbite-db` (Free Managed PostgreSQL)
   - `smartbite-app` (Free Python Web Service with `DATABASE_URL` linked from `smartbite-db` and `JWT_SECRET` auto-generated)
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `uvicorn backend.main:app --host 0.0.0.0 --port $PORT`

### Step 3: Set Admin Environment Variables
When Render prompts for synced (`sync: false`) environment variables during Blueprint creation (or afterward under **smartbite-app → Environment**), provide:
- `ADMIN_EMAIL` — your chosen administrator login email (e.g. `admin@yourdomain.com`)
- `ADMIN_PASSWORD` — a strong password for the administrator account

Save changes and let the service finish deploying. On first startup, `backend/main.py` automatically creates all 9 PostgreSQL tables, seeds the 8 categories, 12 Haldwani restaurants, 40 dishes, and creates your admin account from those environment variables.

### Step 4: Verify the Public HTTPS URL
1. Open the public Render URL shown at the top of your `smartbite-app` dashboard (e.g., `https://smartbite-app.onrender.com`).
2. Verify the health endpoint:
   `https://<your-render-url>/health`
   Expected response:
   ```json
   {
     "success": true,
     "data": {
       "status": "healthy",
       "service": "SmartBite",
       "database": "connected",
       "dishes_loaded": 40,
       "graph_nodes": 16
     },
     "error": null
   }
   ```
3. Open `https://<your-render-url>/` in a browser and run a quick end-to-end smoke test:
   - Register a new customer account and sign in
   - Browse `Explore Food`, test category pills, search box, max-price slider, and sort
   - Add dishes to Cart, proceed to Checkout, select a Haldwani delivery zone, and place an order
   - Track the order on `Track Order` (`SB-XXXX`) and test `Smart Delivery` Dijkstra route finder
   - Sign in on `Admin` with your configured `ADMIN_EMAIL` / `ADMIN_PASSWORD`, dequeue an order via **Process Next**, and update an order's status

---

## 3. Render Free-Tier Limits & Important Notes

- **Cold Starts / Sleep:** Render Free Web Services spin down after ~15 minutes of inactivity. The first request after sleep can take **30–50 seconds** while the container wakes up.
- **Database Expiration:** Render Free Managed PostgreSQL databases expire after **90 days** (check Render's dashboard and current pricing page for exact limits and renewal policies). Export your data with `pg_dump` before expiration if you need to preserve records.
- **Pricing Changes:** Always verify Render's current pricing and free-tier terms at [https://render.com/pricing](https://render.com/pricing).
