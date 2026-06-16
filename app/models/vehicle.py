from datetime import datetime
from app import db


class Vehicle(db.Model):
    __tablename__ = "vehicles"

    id = db.Column(db.Integer, primary_key=True)
    driver_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, unique=True)

    license_plate = db.Column(db.String(20), unique=True, nullable=False)
    make = db.Column(db.String(64), nullable=False)
    model = db.Column(db.String(64), nullable=False)
    year = db.Column(db.Integer, nullable=False)
    color = db.Column(db.String(32), nullable=False)
    capacity = db.Column(db.Integer, default=4)

    # Type: jutc | coaster_bus | mini_bus | taxi | ride_hailing | delivery
    vehicle_type = db.Column(db.String(30), nullable=False, default="ride_hailing")

    # Status: available | reserved | enroute | delayed | out_of_service | offline
    status = db.Column(db.String(20), nullable=False, default="offline")

    # Current GPS location
    current_lat = db.Column(db.Float, nullable=True)
    current_lng = db.Column(db.Float, nullable=True)
    last_location_update = db.Column(db.DateTime, nullable=True)

    is_verified = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    driver = db.relationship("User", backref=db.backref("vehicle", uselist=False))
    bookings = db.relationship("Booking", backref="vehicle", lazy="dynamic")

    DELIVERY_TYPES = {"delivery"}
    RIDE_TYPES = {"jutc", "coaster_bus", "mini_bus", "taxi", "ride_hailing"}

    @property
    def is_delivery_vehicle(self):
        return self.vehicle_type == "delivery"

    @property
    def is_available(self):
        return self.status == "available"

    @property
    def can_accept_booking(self):
        return self.status not in ("out_of_service", "offline") and self.is_verified

    def set_status(self, new_status: str):
        allowed = {"available", "reserved", "enroute", "delayed", "out_of_service", "offline"}
        if new_status not in allowed:
            raise ValueError(f"Invalid vehicle status: {new_status}")
        self.status = new_status
        self.updated_at = datetime.utcnow()

    def update_location(self, lat: float, lng: float):
        self.current_lat = lat
        self.current_lng = lng
        self.last_location_update = datetime.utcnow()

    def to_dict(self):
        return {
            "id": self.id,
            "driver_id": self.driver_id,
            "license_plate": self.license_plate,
            "make": self.make,
            "model": self.model,
            "year": self.year,
            "color": self.color,
            "capacity": self.capacity,
            "vehicle_type": self.vehicle_type,
            "status": self.status,
            "current_lat": self.current_lat,
            "current_lng": self.current_lng,
            "is_verified": self.is_verified,
        }

    def __repr__(self):
        return f"<Vehicle {self.license_plate} [{self.vehicle_type}] - {self.status}>"
