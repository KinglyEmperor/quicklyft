"""Routing blueprint — route calculation, terminal finder, trip planner."""
from flask import Blueprint, render_template, jsonify, request, flash
from flask_login import login_required, current_user

from app.models.other import Terminal
from app.utils.routing import (
    find_nearest_terminals, build_jamaica_graph,
    dijkstra, astar, bfs_path, haversine_km, estimate_fare_jmd, estimate_duration_min
)
from app.utils.decorators import premium_required

routing_bp = Blueprint("routing", __name__)


@routing_bp.route("/terminals")
@login_required
def find_terminals():
    return render_template("customer/find_terminals.html")


@routing_bp.route("/api/terminals/nearby")
@login_required
def api_nearby_terminals():
    try:
        lat = float(request.args.get("lat", 17.9714))
        lng = float(request.args.get("lng", -76.7936))
        radius = float(request.args.get("radius", 5.0))
    except (TypeError, ValueError):
        return jsonify({"error": "Invalid coordinates"}), 400

    terminals = Terminal.query.filter_by(is_active=True).all()
    results = find_nearest_terminals(lat, lng, terminals, radius_km=radius)
    return jsonify({"terminals": results, "count": len(results)})


@routing_bp.route("/plan")
@login_required
def plan_trip():
    return render_template("customer/plan_trip.html")


@routing_bp.route("/api/plan", methods=["POST"])
@login_required
def api_plan_trip():
    data = request.get_json()
    if not data:
        return jsonify({"error": "No data"}), 400

    origin_lat = float(data.get("origin_lat", 0))
    origin_lng = float(data.get("origin_lng", 0))
    dest_lat = float(data.get("dest_lat", 0))
    dest_lng = float(data.get("dest_lng", 0))
    algorithm = data.get("algorithm", "dijkstra")

    # Build graph from active terminals
    terminals = Terminal.query.filter_by(is_active=True).all()

    # Add virtual origin and destination nodes
    from app.utils.routing import Graph, Node, Edge
    graph = build_jamaica_graph(terminals)

    ORIGIN_ID = "origin"
    DEST_ID = "dest"
    graph.add_node(Node(ORIGIN_ID, origin_lat, origin_lng, "Your Location"))
    graph.add_node(Node(DEST_ID, dest_lat, dest_lng, "Destination"))

    # Connect origin/dest to all nearby terminals within 15km
    for t in terminals:
        d_orig = haversine_km(origin_lat, origin_lng, t.lat, t.lng)
        if d_orig <= 15:
            fare = estimate_fare_jmd(d_orig)
            dur = estimate_duration_min(d_orig)
            graph.add_edge(Edge(ORIGIN_ID, str(t.id), d_orig, dur, fare), bidirectional=False)
            graph.add_edge(Edge(str(t.id), ORIGIN_ID, d_orig, dur, fare), bidirectional=False)

        d_dest = haversine_km(dest_lat, dest_lng, t.lat, t.lng)
        if d_dest <= 15:
            fare2 = estimate_fare_jmd(d_dest)
            dur2 = estimate_duration_min(d_dest)
            graph.add_edge(Edge(str(t.id), DEST_ID, d_dest, dur2, fare2), bidirectional=False)
            graph.add_edge(Edge(DEST_ID, str(t.id), d_dest, dur2, fare2), bidirectional=False)

    # Also add direct edge origin -> dest
    direct_dist = haversine_km(origin_lat, origin_lng, dest_lat, dest_lng)
    graph.add_edge(
        Edge(ORIGIN_ID, DEST_ID, direct_dist,
             estimate_duration_min(direct_dist),
             estimate_fare_jmd(direct_dist)),
        bidirectional=True,
    )

    # BFS first to check multi-leg
    bfs_result = bfs_path(graph, ORIGIN_ID, DEST_ID)

    routes = {}

    # Dijkstra — shortest distance
    dijk_dist = dijkstra(graph, ORIGIN_ID, DEST_ID, weight="distance")
    if dijk_dist:
        routes["shortest_distance"] = _serialize_result(dijk_dist, graph)

    # Dijkstra — lowest fare (premium only)
    if current_user.is_premium:
        dijk_fare = dijkstra(graph, ORIGIN_ID, DEST_ID, weight="fare")
        if dijk_fare:
            routes["lowest_fare"] = _serialize_result(dijk_fare, graph)

        # A* — fastest
        astar_result = astar(graph, ORIGIN_ID, DEST_ID, weight="duration")
        if astar_result:
            routes["fastest"] = _serialize_result(astar_result, graph)

    return jsonify({
        "is_multi_leg": bfs_result["is_multi_leg"] if bfs_result else False,
        "legs": bfs_result["legs"] if bfs_result else 1,
        "routes": routes,
        "direct_distance_km": round(direct_dist, 2),
        "is_premium": current_user.is_premium,
    })


def _serialize_result(result: dict, graph) -> dict:
    nodes = []
    for nid in result["path"]:
        node = graph.nodes.get(nid)
        if node:
            nodes.append({"id": nid, "name": node.name, "lat": node.lat, "lng": node.lng})
    return {
        "algorithm": result["algorithm"],
        "weight": result["weight"],
        "total_distance_km": result["total_distance_km"],
        "total_duration_min": result["total_duration_min"],
        "total_fare_jmd": result["total_fare_jmd"],
        "legs": result["legs"],
        "is_multi_leg": result["is_multi_leg"],
        "waypoints": nodes,
    }
