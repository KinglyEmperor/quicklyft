"""
QuickLyft Routing Algorithms
Implements BFS (multi-leg detection), Dijkstra (shortest path / lowest cost), and A* (fastest route).
All algorithms operate on a graph represented as adjacency lists.
In production, these wrap OSRM/Google Maps API calls for real road networks.
"""
import heapq
import math
from collections import deque
from typing import Optional


# ---------------------------------------------------------------------------
# Graph node / edge primitives
# ---------------------------------------------------------------------------

class Node:
    """Represents a location (terminal, waypoint, or user-defined point)."""
    def __init__(self, node_id: str, lat: float, lng: float, name: str = ""):
        self.id = node_id
        self.lat = lat
        self.lng = lng
        self.name = name

    def __repr__(self):
        return f"Node({self.id}, {self.name})"


class Edge:
    """Directed weighted edge between two nodes."""
    def __init__(self, from_id: str, to_id: str, distance_km: float,
                 duration_min: float, fare_jmd: float, road_type: str = "highway"):
        self.from_id = from_id
        self.to_id = to_id
        self.distance_km = distance_km
        self.duration_min = duration_min
        self.fare_jmd = fare_jmd
        self.road_type = road_type  # highway | residential | dirtroad | bridge


class Graph:
    """Adjacency-list graph used for routing."""
    def __init__(self):
        self.nodes: dict[str, Node] = {}
        self.edges: dict[str, list[Edge]] = {}  # from_id -> list of edges

    def add_node(self, node: Node):
        self.nodes[node.id] = node
        if node.id not in self.edges:
            self.edges[node.id] = []

    def add_edge(self, edge: Edge, bidirectional: bool = True):
        self.edges.setdefault(edge.from_id, []).append(edge)
        if bidirectional:
            reverse = Edge(
                edge.to_id, edge.from_id,
                edge.distance_km, edge.duration_min,
                edge.fare_jmd, edge.road_type,
            )
            self.edges.setdefault(edge.to_id, []).append(reverse)

    def neighbors(self, node_id: str) -> list[Edge]:
        return self.edges.get(node_id, [])


# ---------------------------------------------------------------------------
# Utility: haversine distance
# ---------------------------------------------------------------------------

def haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Great-circle distance between two GPS coordinates in km."""
    R = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lng2 - lng1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def estimate_duration_min(distance_km: float, avg_speed_kmh: float = 40.0) -> float:
    return (distance_km / avg_speed_kmh) * 60


def estimate_fare_jmd(distance_km: float, base: float = 300.0, per_km: float = 120.0) -> float:
    return round(base + per_km * distance_km, 2)


# ---------------------------------------------------------------------------
# BFS — multi-leg route detection
# ---------------------------------------------------------------------------

def bfs_path(graph: Graph, start_id: str, end_id: str,
             max_legs: int = 5) -> Optional[dict]:
    """
    BFS to find a path from start to end.
    Returns dict with path (list of node IDs), number of legs, and whether it is multi-leg.
    Returns None if no path exists.
    """
    if start_id not in graph.nodes or end_id not in graph.nodes:
        return None

    queue = deque([[start_id]])
    visited = {start_id}

    while queue:
        path = queue.popleft()
        current = path[-1]

        if current == end_id:
            legs = len(path) - 1
            return {
                "path": path,
                "legs": legs,
                "is_multi_leg": legs > 1,
                "nodes": [graph.nodes[n] for n in path],
            }

        if len(path) > max_legs + 1:
            continue

        for edge in graph.neighbors(current):
            if edge.to_id not in visited:
                visited.add(edge.to_id)
                queue.append(path + [edge.to_id])

    return None  # No path found


# ---------------------------------------------------------------------------
# Dijkstra — shortest path / lowest cost
# ---------------------------------------------------------------------------

def dijkstra(graph: Graph, start_id: str, end_id: str,
             weight: str = "distance") -> Optional[dict]:
    """
    Dijkstra's algorithm.
    weight: 'distance' (km) | 'duration' (minutes) | 'fare' (JMD)
    Returns shortest path dict or None.
    """
    if start_id not in graph.nodes or end_id not in graph.nodes:
        return None

    def edge_weight(e: Edge) -> float:
        if weight == "duration":
            return e.duration_min
        if weight == "fare":
            return e.fare_jmd
        return e.distance_km

    dist = {node_id: float("inf") for node_id in graph.nodes}
    dist[start_id] = 0
    prev: dict[str, Optional[str]] = {node_id: None for node_id in graph.nodes}

    heap = [(0.0, start_id)]

    while heap:
        current_dist, current_id = heapq.heappop(heap)
        if current_dist > dist[current_id]:
            continue
        if current_id == end_id:
            break
        for edge in graph.neighbors(current_id):
            new_dist = dist[current_id] + edge_weight(edge)
            if new_dist < dist[edge.to_id]:
                dist[edge.to_id] = new_dist
                prev[edge.to_id] = current_id
                heapq.heappush(heap, (new_dist, edge.to_id))

    if dist[end_id] == float("inf"):
        return None

    # Reconstruct path
    path = []
    node = end_id
    while node is not None:
        path.append(node)
        node = prev[node]
    path.reverse()

    # Aggregate metrics along path
    total_distance = total_duration = total_fare = 0.0
    for i in range(len(path) - 1):
        for edge in graph.neighbors(path[i]):
            if edge.to_id == path[i + 1]:
                total_distance += edge.distance_km
                total_duration += edge.duration_min
                total_fare += edge.fare_jmd
                break

    return {
        "algorithm": "dijkstra",
        "weight": weight,
        "path": path,
        "legs": len(path) - 1,
        "is_multi_leg": len(path) > 2,
        "total_distance_km": round(total_distance, 2),
        "total_duration_min": round(total_duration, 2),
        "total_fare_jmd": round(total_fare, 2),
        "nodes": [graph.nodes[n] for n in path],
    }


# ---------------------------------------------------------------------------
# A* — heuristic fastest/lowest-cost route
# ---------------------------------------------------------------------------

def astar(graph: Graph, start_id: str, end_id: str,
          weight: str = "distance") -> Optional[dict]:
    """
    A* search with haversine heuristic.
    weight: 'distance' | 'duration' | 'fare'
    """
    if start_id not in graph.nodes or end_id not in graph.nodes:
        return None

    goal = graph.nodes[end_id]

    def heuristic(node_id: str) -> float:
        n = graph.nodes[node_id]
        km = haversine_km(n.lat, n.lng, goal.lat, goal.lng)
        if weight == "duration":
            return estimate_duration_min(km)
        if weight == "fare":
            return 0  # No admissible fare heuristic; fall back to 0
        return km

    def edge_weight(e: Edge) -> float:
        if weight == "duration":
            return e.duration_min
        if weight == "fare":
            return e.fare_jmd
        return e.distance_km

    g_score = {node_id: float("inf") for node_id in graph.nodes}
    g_score[start_id] = 0
    f_score = {node_id: float("inf") for node_id in graph.nodes}
    f_score[start_id] = heuristic(start_id)
    prev: dict[str, Optional[str]] = {node_id: None for node_id in graph.nodes}

    heap = [(f_score[start_id], start_id)]
    closed: set[str] = set()

    while heap:
        _, current_id = heapq.heappop(heap)
        if current_id in closed:
            continue
        if current_id == end_id:
            break
        closed.add(current_id)

        for edge in graph.neighbors(current_id):
            if edge.to_id in closed:
                continue
            tentative_g = g_score[current_id] + edge_weight(edge)
            if tentative_g < g_score[edge.to_id]:
                g_score[edge.to_id] = tentative_g
                f_score[edge.to_id] = tentative_g + heuristic(edge.to_id)
                prev[edge.to_id] = current_id
                heapq.heappush(heap, (f_score[edge.to_id], edge.to_id))

    if g_score[end_id] == float("inf"):
        return None

    path = []
    node = end_id
    while node is not None:
        path.append(node)
        node = prev[node]
    path.reverse()

    total_distance = total_duration = total_fare = 0.0
    for i in range(len(path) - 1):
        for edge in graph.neighbors(path[i]):
            if edge.to_id == path[i + 1]:
                total_distance += edge.distance_km
                total_duration += edge.duration_min
                total_fare += edge.fare_jmd
                break

    return {
        "algorithm": "astar",
        "weight": weight,
        "path": path,
        "legs": len(path) - 1,
        "is_multi_leg": len(path) > 2,
        "total_distance_km": round(total_distance, 2),
        "total_duration_min": round(total_duration, 2),
        "total_fare_jmd": round(total_fare, 2),
        "nodes": [graph.nodes[n] for n in path],
    }


# ---------------------------------------------------------------------------
# Deviation detection
# ---------------------------------------------------------------------------

DEVIATION_THRESHOLD_KM = 0.3  # 300 metres


def is_vehicle_deviated(vehicle_lat: float, vehicle_lng: float,
                        route_polyline: list[list[float]]) -> bool:
    """
    Returns True if the vehicle is more than DEVIATION_THRESHOLD_KM
    from the nearest point on the planned route polyline.
    """
    if not route_polyline:
        return False
    min_dist = min(
        haversine_km(vehicle_lat, vehicle_lng, pt[0], pt[1])
        for pt in route_polyline
    )
    return min_dist > DEVIATION_THRESHOLD_KM


# ---------------------------------------------------------------------------
# Terminal proximity search
# ---------------------------------------------------------------------------

def find_nearest_terminals(user_lat: float, user_lng: float,
                           terminals: list, radius_km: float = 5.0) -> list[dict]:
    """
    Returns terminals within radius_km of the user, sorted by distance.
    Each terminal should have .lat, .lng, and .to_dict() method.
    """
    results = []
    for terminal in terminals:
        dist = haversine_km(user_lat, user_lng, terminal.lat, terminal.lng)
        if dist <= radius_km:
            d = terminal.to_dict()
            d["distance_km"] = round(dist, 3)
            d["walking_minutes"] = round(dist / 0.083, 1)  # ~5 km/h walk
            results.append(d)
    results.sort(key=lambda x: x["distance_km"])
    return results


# ---------------------------------------------------------------------------
# Build a sample Jamaica road graph from terminals
# ---------------------------------------------------------------------------

def build_jamaica_graph(terminals: list) -> Graph:
    """
    Builds a lightweight Graph from a list of Terminal DB objects.
    Edges are estimated using haversine distances between all pairs of terminals
    that are within 20 km of each other.
    """
    graph = Graph()
    for t in terminals:
        graph.add_node(Node(str(t.id), t.lat, t.lng, t.name))

    for i, t1 in enumerate(terminals):
        for t2 in terminals[i + 1:]:
            dist = haversine_km(t1.lat, t1.lng, t2.lat, t2.lng)
            if dist <= 20.0:
                fare = estimate_fare_jmd(dist)
                duration = estimate_duration_min(dist)
                edge = Edge(str(t1.id), str(t2.id), dist, duration, fare)
                graph.add_edge(edge)

    return graph
