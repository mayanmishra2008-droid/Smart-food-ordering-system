"""Custom MinHeap and Weighted Graph with Dijkstra's Shortest Path algorithm."""

from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple


class MinHeap:
    """Binary Min-Heap implemented from scratch (no heapq) for Dijkstra's priority queue."""

    def __init__(self) -> None:
        self._heap: List[Tuple[float, Any]] = []

    def is_empty(self) -> bool:
        """Return True when the heap has no elements."""
        return len(self._heap) == 0

    def push(self, priority: float, item: Any) -> None:
        """Insert `(priority, item)` and restore heap property in O(log N)."""
        self._heap.append((priority, item))
        self._sift_up(len(self._heap) - 1)

    def pop(self) -> Tuple[float, Any]:
        """Remove and return the minimum `(priority, item)` pair in O(log N)."""
        if not self._heap:
            raise IndexError("Cannot pop from an empty MinHeap")
        top = self._heap[0]
        last = self._heap.pop()
        if self._heap:
            self._heap[0] = last
            self._sift_down(0)
        return top

    def _sift_up(self, index: int) -> None:
        while index > 0:
            parent = (index - 1) // 2
            if self._heap[index][0] < self._heap[parent][0]:
                self._heap[index], self._heap[parent] = self._heap[parent], self._heap[index]
                index = parent
            else:
                break

    def _sift_down(self, index: int) -> None:
        size = len(self._heap)
        while True:
            left = 2 * index + 1
            right = 2 * index + 2
            smallest = index

            if left < size and self._heap[left][0] < self._heap[smallest][0]:
                smallest = left
            if right < size and self._heap[right][0] < self._heap[smallest][0]:
                smallest = right

            if smallest != index:
                self._heap[index], self._heap[smallest] = self._heap[smallest], self._heap[index]
                index = smallest
            else:
                break

    def __len__(self) -> int:
        return len(self._heap)


@dataclass
class Edge:
    """Directed weighted edge in the road network."""

    target: str
    weight: float
    road_name: str = ""


class WeightedGraph:
    """Adjacency-list weighted graph supporting Dijkstra's shortest path algorithm."""

    def __init__(self) -> None:
        self.nodes: Dict[str, Dict[str, Any]] = {}
        self.adjacency: Dict[str, List[Edge]] = {}

    def add_node(self, node_id: str, **metadata: Any) -> None:
        """Register a vertex with geographic and descriptive metadata."""
        self.nodes[node_id] = {"id": node_id, **metadata}
        if node_id not in self.adjacency:
            self.adjacency[node_id] = []

    def add_edge(
        self,
        u: str,
        v: str,
        weight: float,
        bidirectional: bool = True,
        road_name: str = "",
    ) -> None:
        """Add a weighted road edge (and reverse edge when bidirectional=True)."""
        if u not in self.nodes or v not in self.nodes:
            raise ValueError(f"Both nodes '{u}' and '{v}' must exist before adding edge")
        if weight < 0:
            raise ValueError("Dijkstra requires non-negative edge weights")

        self.adjacency[u].append(Edge(target=v, weight=round(float(weight), 2), road_name=road_name))
        if bidirectional:
            self.adjacency[v].append(Edge(target=u, weight=round(float(weight), 2), road_name=road_name))

    def get_all_edges(self) -> List[Dict[str, Any]]:
        """Return deduplicated undirected edges for frontend map rendering."""
        seen = set()
        edges: List[Dict[str, Any]] = []
        for u, neighbors in self.adjacency.items():
            for edge in neighbors:
                pair = tuple(sorted((u, edge.target)))
                if pair in seen:
                    continue
                seen.add(pair)
                edges.append(
                    {
                        "from": u,
                        "to": edge.target,
                        "distance_km": edge.weight,
                        "road_name": edge.road_name,
                    }
                )
        return edges

    def dijkstra(
        self,
        start_id: str,
        end_id: str,
        avg_speed_kmh: float = 24.0,
        handoff_minutes: int = 5,
    ) -> Optional[Dict[str, Any]]:
        """Compute shortest path from `start_id` to `end_id` using custom MinHeap.

        Time complexity: O((V + E) log V).
        Returns route nodes, segment breakdown, total distance (km), and ETA (minutes).
        """
        if start_id not in self.nodes or end_id not in self.nodes:
            return None

        distances: Dict[str, float] = {node_id: float("inf") for node_id in self.nodes}
        previous: Dict[str, Optional[str]] = {node_id: None for node_id in self.nodes}
        previous_edge: Dict[str, Optional[Edge]] = {node_id: None for node_id in self.nodes}
        visited = set()

        distances[start_id] = 0.0
        pq = MinHeap()
        pq.push(0.0, start_id)

        while not pq.is_empty():
            current_dist, current = pq.pop()
            if current in visited:
                continue
            visited.add(current)

            if current == end_id:
                break

            if current_dist > distances[current]:
                continue

            for edge in self.adjacency.get(current, []):
                if edge.target in visited:
                    continue
                candidate = current_dist + edge.weight
                if candidate < distances[edge.target]:
                    distances[edge.target] = candidate
                    previous[edge.target] = current
                    previous_edge[edge.target] = edge
                    pq.push(candidate, edge.target)

        if distances[end_id] == float("inf"):
            return None

        # Reconstruct node path from end_id back to start_id
        path_ids: List[str] = []
        cursor: Optional[str] = end_id
        while cursor is not None:
            path_ids.append(cursor)
            cursor = previous[cursor]
        path_ids.reverse()

        segments: List[Dict[str, Any]] = []
        for idx in range(len(path_ids) - 1):
            u = path_ids[idx]
            v = path_ids[idx + 1]
            edge_info = previous_edge[v]
            segments.append(
                {
                    "from_node": u,
                    "to_node": v,
                    "from_name": self.nodes[u].get("name", u),
                    "to_name": self.nodes[v].get("name", v),
                    "road_name": edge_info.road_name if edge_info else "",
                    "distance_km": edge_info.weight if edge_info else 0.0,
                }
            )

        total_km = round(distances[end_id], 2)
        travel_minutes = round((total_km / avg_speed_kmh) * 60)
        eta_minutes = max(5, int(travel_minutes + handoff_minutes))

        return {
            "origin": self.nodes[start_id],
            "destination": self.nodes[end_id],
            "path": [self.nodes[nid] for nid in path_ids],
            "path_ids": path_ids,
            "segments": segments,
            "total_distance_km": total_km,
            "eta_minutes": eta_minutes,
            "nodes_explored": len(visited),
        }
