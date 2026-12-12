"""Haldwani, Uttarakhand Weighted Road Graph for SmartBite Route Optimization.

Coordinates are calibrated against OpenStreetMap around Haldwani (29.22 N, 79.51 E)
with 5 restaurant hub nodes (R1-R5), 5 major traffic junctions (J1-J5),
and 6 customer delivery zones (C1-C6).
"""

import math
from typing import Dict, List, Tuple

from backend.algorithms.graph import WeightedGraph


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate great-circle distance in kilometers between two GPS points."""
    earth_radius_km = 6371.0
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lon2 - lon1)

    a = (
        math.sin(d_phi / 2) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2) ** 2
    )
    return 2 * earth_radius_km * math.atan2(math.sqrt(a), math.sqrt(1 - a))


# 16 Haldwani nodes: 5 restaurant hubs, 5 road junctions, 6 customer zones
HALDWANI_NODES: List[Dict] = [
    # Restaurant Hubs (R1 - R5)
    {
        "id": "R1",
        "name": "Tikonia Kitchen Hub",
        "type": "restaurant",
        "area": "Tikonia, Nainital Road",
        "lat": 29.2271,
        "lon": 79.5309,
    },
    {
        "id": "R2",
        "name": "Mukhani Food Court",
        "type": "restaurant",
        "area": "Mukhani, Kaladhungi Road",
        "lat": 29.2183,
        "lon": 79.5130,
    },
    {
        "id": "R3",
        "name": "Heera Nagar Culinary Square",
        "type": "restaurant",
        "area": "Heera Nagar",
        "lat": 29.2139,
        "lon": 79.5190,
    },
    {
        "id": "R4",
        "name": "Kathgodam Hillside Kitchens",
        "type": "restaurant",
        "area": "Kathgodam, Ranibagh Road",
        "lat": 29.2680,
        "lon": 79.5450,
    },
    {
        "id": "R5",
        "name": "Rampur Road Spice Hub",
        "type": "restaurant",
        "area": "Rampur Road, Transport Nagar",
        "lat": 29.2035,
        "lon": 79.5110,
    },
    # Road Junctions (J1 - J5)
    {
        "id": "J1",
        "name": "Kaladhungi Chauraha",
        "type": "junction",
        "area": "Kaladhungi Road Junction",
        "lat": 29.2185,
        "lon": 79.5100,
    },
    {
        "id": "J2",
        "name": "Nawabganj Canal Crossing",
        "type": "junction",
        "area": "Nainital Road",
        "lat": 29.2365,
        "lon": 79.5280,
    },
    {
        "id": "J3",
        "name": "Unchapul Crossing",
        "type": "junction",
        "area": "Unchapul, Kaladhungi Road",
        "lat": 29.2259,
        "lon": 79.4974,
    },
    {
        "id": "J4",
        "name": "Mandi Bareilly Crossing",
        "type": "junction",
        "area": "Bareilly-Rampur Link Road",
        "lat": 29.2085,
        "lon": 79.5235,
    },
    {
        "id": "J5",
        "name": "Kumaon Colony Junction",
        "type": "junction",
        "area": "Central Haldwani",
        "lat": 29.2225,
        "lon": 79.5165,
    },
    # Customer Delivery Zones (C1 - C6)
    {
        "id": "C1",
        "name": "Kusumkhera",
        "type": "customer",
        "area": "Kusumkhera Residential Zone",
        "lat": 29.2199,
        "lon": 79.5000,
    },
    {
        "id": "C2",
        "name": "Lamachaur",
        "type": "customer",
        "area": "Lamachaur, Kaladhungi Hwy",
        "lat": 29.2230,
        "lon": 79.4311,
    },
    {
        "id": "C3",
        "name": "Bhotia Parao",
        "type": "customer",
        "area": "Bhotia Parao, Nainital Rd",
        "lat": 29.2250,
        "lon": 79.5180,
    },
    {
        "id": "C4",
        "name": "Mukhani Residential",
        "type": "customer",
        "area": "Mukhani Sector & Lal Danth",
        "lat": 29.2155,
        "lon": 79.5085,
    },
    {
        "id": "C5",
        "name": "Kathgodam Colony",
        "type": "customer",
        "area": "Kathgodam Railway Colony",
        "lat": 29.2620,
        "lon": 79.5415,
    },
    {
        "id": "C6",
        "name": "Subhash Nagar",
        "type": "customer",
        "area": "Subhash Nagar & Civil Lines",
        "lat": 29.2195,
        "lon": 79.5255,
    },
]

# Road connections: (node_u, node_v, road_name)
HALDWANI_ROAD_LINKS: List[Tuple[str, str, str]] = [
    ("R1", "J2", "Nainital Road North"),
    ("R1", "C6", "Civil Lines Link Road"),
    ("R1", "C3", "Tikonia - Bhotia Parao Rd"),
    ("R2", "J1", "Kaladhungi Road Central"),
    ("R2", "J5", "Mukhani - Kumaon Colony Rd"),
    ("R2", "C4", "Mukhani Internal Rd"),
    ("R2", "R3", "Mukhani - Heera Nagar Rd"),
    ("R3", "C6", "Heera Nagar - Subhash Nagar Rd"),
    ("R3", "J4", "Heera Nagar - Mandi Rd"),
    ("R3", "C4", "Heera Nagar - Mukhani Rd"),
    ("R4", "C5", "Kathgodam Station Rd"),
    ("R4", "J2", "Nainital Highway"),
    ("R5", "J4", "Rampur - Mandi Bypass"),
    ("R5", "C4", "Rampur Rd - Mukhani Link"),
    ("R5", "J1", "Rampur - Kaladhungi Connector"),
    ("J1", "C1", "Kaladhungi Rd - Kusumkhera"),
    ("J1", "J3", "Unchapul Link Rd"),
    ("J1", "C4", "Kaladhungi - Mukhani Lane"),
    ("J2", "C5", "Canal Rd - Kathgodam"),
    ("J2", "C3", "Nainital Rd - Bhotia Parao"),
    ("J3", "C1", "Unchapul - Kusumkhera Rd"),
    ("J3", "C2", "Kaladhungi Highway West (Lamachaur)"),
    ("J5", "C3", "Bhotia Parao Link"),
    ("J5", "C6", "Kumaon Colony - Subhash Nagar"),
    ("C1", "C2", "Kusumkhera - Lamachaur Rd"),
    ("C3", "C6", "Bhotia Parao - Civil Lines"),
    ("J4", "C6", "Bareilly Rd - Subhash Nagar"),
]

ROAD_TORTUOSITY_FACTOR = 1.25


def build_haldwani_graph() -> WeightedGraph:
    """Build and return the Haldwani road network WeightedGraph."""
    graph = WeightedGraph()
    node_lookup: Dict[str, Dict] = {}

    for node in HALDWANI_NODES:
        graph.add_node(
            node["id"],
            name=node["name"],
            type=node["type"],
            area=node["area"],
            lat=node["lat"],
            lon=node["lon"],
        )
        node_lookup[node["id"]] = node

    for u, v, road_name in HALDWANI_ROAD_LINKS:
        nu = node_lookup[u]
        nv = node_lookup[v]
        straight_km = haversine_km(nu["lat"], nu["lon"], nv["lat"], nv["lon"])
        road_km = round(max(0.3, straight_km * ROAD_TORTUOSITY_FACTOR), 2)
        graph.add_edge(u, v, road_km, bidirectional=True, road_name=road_name)

    return graph


def get_customer_zones() -> List[Dict]:
    """Return the 6 Haldwani customer delivery zone nodes."""
    return [n for n in HALDWANI_NODES if n["type"] == "customer"]


def get_restaurant_hubs() -> List[Dict]:
    """Return the 5 Haldwani restaurant hub nodes."""
    return [n for n in HALDWANI_NODES if n["type"] == "restaurant"]
