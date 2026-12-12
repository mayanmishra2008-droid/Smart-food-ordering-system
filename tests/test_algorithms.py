"""Unit tests for all SmartBite DSA modules and Haldwani Weighted Graph."""

import sys
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.algorithms.graph import MinHeap, WeightedGraph
from backend.algorithms.hash_map import HashMap
from backend.algorithms.queue import LinkedListQueue
from backend.algorithms.searching import (
    binary_search_by_id,
    binary_search_max_price,
    linear_search_items,
)
from backend.algorithms.sorting import merge_sort
from backend.data.haldwani_graph import (
    HALDWANI_NODES,
    build_haldwani_graph,
    get_customer_zones,
    get_restaurant_hubs,
)


class TestSearchingAlgorithms(unittest.TestCase):
    def setUp(self) -> None:
        self.dishes = [
            {"id": 10, "name": "Kumaoni Raita", "price": 90.0, "restaurant": "Kumaon Darbar"},
            {"id": 3, "name": "Bhatt Ki Churkani", "price": 240.0, "restaurant": "Pahadi Rasoi"},
            {"id": 7, "name": "Veg Hakka Noodles", "price": 180.0, "restaurant": "Naini Wok"},
            {"id": 1, "name": "Paneer Butter Masala", "price": 290.0, "restaurant": "Tikonia Tandoor"},
            {"id": 5, "name": "Margherita Pizza", "price": 349.0, "restaurant": "Haldwani Crust"},
        ]

    def test_linear_search_matches_tokens(self) -> None:
        results = linear_search_items(
            self.dishes,
            "kumaoni",
            lambda d: (d["name"], d["restaurant"]),
        )
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["id"], 10)

        empty_query = linear_search_items(self.dishes, "   ", lambda d: (d["name"],))
        self.assertEqual(len(empty_query), len(self.dishes))

    def test_binary_search_by_id(self) -> None:
        sorted_by_id = merge_sort(self.dishes, key_fn=lambda d: d["id"])
        found = binary_search_by_id(sorted_by_id, 7, lambda d: d["id"])
        self.assertIsNotNone(found)
        self.assertEqual(found["name"], "Veg Hakka Noodles")

        missing = binary_search_by_id(sorted_by_id, 999, lambda d: d["id"])
        self.assertIsNone(missing)

    def test_binary_search_max_price(self) -> None:
        sorted_by_price = merge_sort(self.dishes, key_fn=lambda d: d["price"])
        under_240 = binary_search_max_price(sorted_by_price, 240.0, lambda d: d["price"])
        self.assertEqual([d["id"] for d in under_240], [10, 7, 3])

        under_50 = binary_search_max_price(sorted_by_price, 50.0, lambda d: d["price"])
        self.assertEqual(under_50, [])


class TestMergeSort(unittest.TestCase):
    def test_merge_sort_ascending_descending_and_stability(self) -> None:
        items = [
            {"id": 1, "price": 200, "tag": "first"},
            {"id": 2, "price": 100, "tag": "only"},
            {"id": 3, "price": 200, "tag": "second"},
            {"id": 4, "price": 150, "tag": "mid"},
        ]
        asc = merge_sort(items, key_fn=lambda x: x["price"])
        self.assertEqual([x["id"] for x in asc], [2, 4, 1, 3])

        desc = merge_sort(items, key_fn=lambda x: x["price"], reverse=True)
        self.assertEqual([x["price"] for x in desc], [200, 200, 150, 100])


class TestLinkedListQueue(unittest.TestCase):
    def test_fifo_enqueue_dequeue_and_remove(self) -> None:
        q: LinkedListQueue[str] = LinkedListQueue()
        self.assertTrue(q.is_empty())
        q.enqueue("SB-1001")
        q.enqueue("SB-1002")
        q.enqueue("SB-1003")
        self.assertEqual(len(q), 3)
        self.assertEqual(q.peek(), "SB-1001")
        self.assertEqual(q.to_list(), ["SB-1001", "SB-1002", "SB-1003"])

        self.assertEqual(q.dequeue(), "SB-1001")
        self.assertTrue(q.remove_where(lambda code: code == "SB-1003"))
        self.assertEqual(q.to_list(), ["SB-1002"])
        self.assertEqual(q.dequeue(), "SB-1002")
        self.assertIsNone(q.dequeue())
        self.assertTrue(q.is_empty())


class TestHashMap(unittest.TestCase):
    def test_put_get_update_delete_and_resize(self) -> None:
        hm: HashMap[str, int] = HashMap(initial_capacity=7)
        for i in range(40):
            hm.put(f"SB-{1000 + i}", i)

        self.assertEqual(len(hm), 40)
        self.assertEqual(hm.get("SB-1025"), 25)
        hm.put("SB-1025", 999)
        self.assertEqual(hm.get("SB-1025"), 999)
        self.assertTrue(hm.contains("SB-1000"))
        self.assertTrue(hm.delete("SB-1000"))
        self.assertFalse(hm.contains("SB-1000"))
        self.assertIsNone(hm.get("SB-1000"))


class TestMinHeapAndHaldwaniGraph(unittest.TestCase):
    def test_min_heap_ordering(self) -> None:
        heap = MinHeap()
        for val in [7.2, 1.5, 4.0, 0.8, 3.3]:
            heap.push(val, f"node-{val}")

        popped = []
        while not heap.is_empty():
            popped.append(heap.pop()[0])
        self.assertEqual(popped, [0.8, 1.5, 3.3, 4.0, 7.2])

    def test_dijkstra_on_custom_graph(self) -> None:
        g = WeightedGraph()
        for nid in ["A", "B", "C", "D"]:
            g.add_node(nid, name=nid)
        g.add_edge("A", "B", 1.0, road_name="AB")
        g.add_edge("B", "C", 2.0, road_name="BC")
        g.add_edge("A", "D", 1.5, road_name="AD")
        g.add_edge("D", "C", 0.5, road_name="DC")

        res = g.dijkstra("A", "C")
        self.assertIsNotNone(res)
        self.assertEqual(res["path_ids"], ["A", "D", "C"])
        self.assertEqual(res["total_distance_km"], 2.0)

    def test_haldwani_graph_completeness_and_routes(self) -> None:
        graph = build_haldwani_graph()
        self.assertEqual(len(HALDWANI_NODES), 16)
        self.assertEqual(len(get_restaurant_hubs()), 5)
        self.assertEqual(len(get_customer_zones()), 6)

        for r in get_restaurant_hubs():
            for c in get_customer_zones():
                route = graph.dijkstra(r["id"], c["id"])
                self.assertIsNotNone(route, f"Missing path from {r['id']} to {c['id']}")
                self.assertGreater(route["total_distance_km"], 0)
                self.assertGreaterEqual(route["eta_minutes"], 5)
                self.assertEqual(route["path_ids"][0], r["id"])
                self.assertEqual(route["path_ids"][-1], c["id"])


if __name__ == "__main__":
    unittest.main()
