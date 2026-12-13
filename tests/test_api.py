"""End-to-end API integration tests using httpx AsyncClient + ASGITransport."""

import os
import sys
import tempfile
import unittest
from pathlib import Path

import httpx

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

# Configure isolated test environment BEFORE importing backend app
_TEMP_DIR = tempfile.TemporaryDirectory()
_TEST_DB_PATH = Path(_TEMP_DIR.name) / "test_smartbite.db"
os.environ["DATABASE_URL"] = f"sqlite:///{_TEST_DB_PATH.as_posix()}"
os.environ["JWT_SECRET"] = "test-secret-key-for-smartbite-ci"
os.environ["ADMIN_EMAIL"] = "admin@smartbite.test"
os.environ["ADMIN_PASSWORD"] = "TestAdminPass!99"

from backend.main import app  # noqa: E402


class TestSmartBiteAPI(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self) -> None:
        self.lifespan_cm = app.router.lifespan_context(app)
        await self.lifespan_cm.__aenter__()
        transport = httpx.ASGITransport(app=app)
        self.client = httpx.AsyncClient(transport=transport, base_url="http://testserver")

    async def asyncTearDown(self) -> None:
        await self.client.aclose()
        await self.lifespan_cm.__aexit__(None, None, None)

    @classmethod
    def tearDownClass(cls) -> None:
        from backend.database import engine
        engine.dispose()
        _TEMP_DIR.cleanup()

    async def test_01_health_and_seed_counts(self) -> None:
        res = await self.client.get("/health")
        self.assertEqual(res.status_code, 200)
        body = res.json()
        self.assertTrue(body["success"])
        self.assertEqual(body["data"]["dishes_loaded"], 40)
        self.assertEqual(body["data"]["graph_nodes"], 16)

        cats = (await self.client.get("/api/categories")).json()
        self.assertEqual(len(cats["data"]["categories"]), 8)

        rests = (await self.client.get("/api/restaurants")).json()
        self.assertEqual(rests["data"]["count"], 12)
        rest_imgs = [r["image_url"] for r in rests["data"]["restaurants"]]
        self.assertEqual(len(set(rest_imgs)), 12)

        foods = (await self.client.get("/api/foods")).json()["data"]["foods"]
        self.assertEqual(len(foods), 40)
        food_imgs = [f["image_url"] for f in foods]
        self.assertEqual(len(set(food_imgs)), 40)
        for img_path in set(rest_imgs + food_imgs):
            img_res = await self.client.get(img_path)
            self.assertEqual(img_res.status_code, 200, f"Missing image {img_path}")

    async def test_02_dsa_search_filter_sort_endpoints(self) -> None:
        search_res = (await self.client.get("/api/foods/search?q=kumaoni")).json()
        self.assertTrue(search_res["success"])
        self.assertGreaterEqual(search_res["data"]["count"], 1)

        filter_res = (await self.client.get("/api/foods?max_price=200&sort=price_asc")).json()
        foods = filter_res["data"]["foods"]
        self.assertGreater(len(foods), 0)
        prices = [f["price"] for f in foods]
        self.assertTrue(all(p <= 200 for p in prices))
        self.assertEqual(prices, sorted(prices))

        first_id = foods[0]["id"]
        one = (await self.client.get(f"/api/foods/{first_id}")).json()
        self.assertEqual(one["data"]["food"]["id"], first_id)

    async def test_03_delivery_dijkstra_route(self) -> None:
        graph_res = (await self.client.get("/api/delivery/graph")).json()
        self.assertEqual(len(graph_res["data"]["customer_zones"]), 6)

        route_res = await self.client.post(
            "/api/delivery/route",
            json={"restaurant_id": 1, "destination_node": "C2"},
        )
        self.assertEqual(route_res.status_code, 200)
        data = route_res.json()["data"]
        self.assertEqual(data["path_ids"][-1], "C2")
        self.assertGreater(data["total_distance_km"], 0)
        self.assertGreaterEqual(data["eta_minutes"], 5)

    async def test_04_auth_cart_checkout_track_and_admin_queue(self) -> None:
        reg = await self.client.post(
            "/api/auth/register",
            json={
                "full_name": "Rohan Rawat",
                "email": "rohan@haldwani.in",
                "phone": "9876543210",
                "password": "password123",
            },
        )
        self.assertEqual(reg.status_code, 201)
        cust_token = reg.json()["data"]["access_token"]
        cust_headers = {"Authorization": f"Bearer {cust_token}"}

        forbidden = await self.client.get("/api/admin/overview", headers=cust_headers)
        self.assertEqual(forbidden.status_code, 403)

        foods = (await self.client.get("/api/foods")).json()["data"]["foods"]
        food_id = foods[0]["id"]
        cart_add = await self.client.post(
            "/api/cart/items",
            json={"food_item_id": food_id, "quantity": 2},
            headers=cust_headers,
        )
        self.assertEqual(cart_add.status_code, 200)
        self.assertEqual(cart_add.json()["data"]["item_count"], 2)

        order_res = await self.client.post(
            "/api/orders",
            json={
                "customer_name": "Rohan Rawat",
                "customer_phone": "9876543210",
                "delivery_zone_id": "C1",
                "delivery_address": "Lane 5, Kusumkhera, Haldwani",
                "instructions": "Call on arrival",
                "payment_method": "simulated_online",
            },
            headers=cust_headers,
        )
        self.assertEqual(order_res.status_code, 201)
        order = order_res.json()["data"]["order"]
        order_code = order["order_code"]
        self.assertEqual(order["status"], "Order Placed")
        self.assertIsNotNone(order["delivery"])
        self.assertEqual(order["payment"]["status"], "simulated_paid")

        cart_after = (await self.client.get("/api/cart", headers=cust_headers)).json()["data"]
        self.assertEqual(cart_after["item_count"], 0)

        track = (await self.client.get(f"/api/orders/{order_code}")).json()["data"]["order"]
        self.assertEqual(track["order_code"], order_code)
        self.assertGreater(len(track["delivery"]["path_ids"]), 1)

        admin_login = await self.client.post(
            "/api/auth/login",
            json={"email": "admin@smartbite.test", "password": "TestAdminPass!99"},
        )
        self.assertEqual(admin_login.status_code, 200)
        admin_token = admin_login.json()["data"]["access_token"]
        admin_headers = {"Authorization": f"Bearer {admin_token}"}

        queue_before = (await self.client.get("/api/admin/queue", headers=admin_headers)).json()["data"]
        self.assertGreaterEqual(queue_before["count"], 2)

        deq1 = await self.client.post("/api/admin/queue/dequeue", headers=admin_headers)
        self.assertEqual(deq1.status_code, 200)
        self.assertEqual(deq1.json()["data"]["processed_order"]["status"], "Confirmed")

        upd = await self.client.patch(
            f"/api/admin/orders/{order['id']}/status",
            json={"status": "Preparing"},
            headers=admin_headers,
        )
        self.assertEqual(upd.status_code, 200)
        self.assertEqual(upd.json()["data"]["order"]["status"], "Preparing")

        created_food = await self.client.post(
            "/api/admin/foods",
            json={
                "restaurant_id": 1,
                "category_id": 1,
                "name": "Test Pahadi Thali",
                "description": "Special test platter",
                "price": 260.0,
                "is_veg": True,
                "rating": 4.7,
                "prep_time_min": 20,
            },
            headers=admin_headers,
        )
        self.assertEqual(created_food.status_code, 201)
        new_food_id = created_food.json()["data"]["food"]["id"]

        edited_food = await self.client.put(
            f"/api/admin/foods/{new_food_id}",
            json={"price": 275.0},
            headers=admin_headers,
        )
        self.assertEqual(edited_food.status_code, 200)
        self.assertEqual(edited_food.json()["data"]["food"]["price"], 275.0)

        deleted_food = await self.client.delete(f"/api/admin/foods/{new_food_id}", headers=admin_headers)
        self.assertEqual(deleted_food.status_code, 200)


if __name__ == "__main__":
    unittest.main()
