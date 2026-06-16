from datetime import datetime
from app import db


class Route(db.Model):
    __tablename__ = "routes"

    id = db.Column(db.Integer, primary_key=True)

    origin_address = db.Column(db.String(256), nullable=False)
    origin_lat = db.Column(db.Float, nullable=False)
    origin_lng = db.Column(db.Float, nullable=False)

    destination_address = db.Column(db.String(256), nullable=False)
    destination_lat = db.Column(db.Float, nullable=False)
    destination_lng = db.Column(db.Float, nullable=False)

    # Algorithm: dijkstra | astar | bfs
    algorithm = db.Column(db.String(20), default="dijkstra")

    distance_km = db.Column(db.Float, nullable=True)
    duration_minutes = db.Column(db.Float, nullable=True)
    estimated_fare = db.Column(db.Float, nullable=True)

    # Stored as JSON string: list of [lat, lng] waypoints
    polyline = db.Column(db.Text, nullable=True)

    is_optimized = db.Column(db.Boolean, default=False)
    is_multi_leg = db.Column(db.Boolean, default=False)
    legs_json = db.Column(db.Text, nullable=True)  # JSON array of leg info

    # High-risk zones avoided flag
    avoids_high_risk = db.Column(db.Boolean, default=False)

    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationships (one route per booking)
    booking = db.relationship("Booking", backref="route", uselist=False)

    def to_dict(self):
        import json

        return {
            "id": self.id,
            "origin_address": self.origin_address,
            "origin_lat": self.origin_lat,
            "origin_lng": self.origin_lng,
            "destination_address": self.destination_address,
            "destination_lat": self.destination_lat,
            "destination_lng": self.destination_lng,
            "algorithm": self.algorithm,
            "distance_km": self.distance_km,
            "duration_minutes": self.duration_minutes,
            "estimated_fare": self.estimated_fare,
            "polyline": json.loads(self.polyline) if self.polyline else [],
            "is_optimized": self.is_optimized,
            "is_multi_leg": self.is_multi_leg,
            "legs": json.loads(self.legs_json) if self.legs_json else [],
        }

    def __repr__(self):
        return f"<Route {self.origin_address} → {self.destination_address} [{self.algorithm}]>"
