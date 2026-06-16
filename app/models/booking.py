from datetime import datetime
from app import db


class Booking(db.Model):
    __tablename__ = "bookings"

    id = db.Column(db.Integer, primary_key=True)
    reference = db.Column(db.String(20), unique=True, nullable=False)

    customer_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    driver_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    vehicle_id = db.Column(db.Integer, db.ForeignKey("vehicles.id"), nullable=True)
    route_id = db.Column(db.Integer, db.ForeignKey("routes.id"), nullable=True)

    # Type: ride | delivery
    booking_type = db.Column(db.String(20), nullable=False, default="ride")

    # Ride type (for ride bookings): uberx | uberxl | uberblack | comfort | bus | taxi
    ride_type = db.Column(db.String(30), nullable=True)

    # Status: pending | driver_assigned | active | completed | cancelled
    status = db.Column(db.String(30), nullable=False, default="pending")

    # Scheduling
    is_advance = db.Column(db.Boolean, default=False)
    scheduled_at = db.Column(db.DateTime, nullable=True)

    pickup_address = db.Column(db.String(256), nullable=False)
    pickup_lat = db.Column(db.Float, nullable=False)
    pickup_lng = db.Column(db.Float, nullable=False)

    dropoff_address = db.Column(db.String(256), nullable=False)
    dropoff_lat = db.Column(db.Float, nullable=False)
    dropoff_lng = db.Column(db.Float, nullable=False)

    # Payment relationship
    is_paid = db.Column(db.Boolean, default=False)
    payment_timing = db.Column(db.String(20), default="before")  # before | after

    # Safety
    find_me_active = db.Column(db.Boolean, default=False)
    find_me_activated_at = db.Column(db.DateTime, nullable=True)

    # Deviation detection
    deviation_detected = db.Column(db.Boolean, default=False)
    deviation_at = db.Column(db.DateTime, nullable=True)

    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    started_at = db.Column(db.DateTime, nullable=True)
    completed_at = db.Column(db.DateTime, nullable=True)
    cancelled_at = db.Column(db.DateTime, nullable=True)
    cancellation_reason = db.Column(db.String(256), nullable=True)

    # Relationships
    customer = db.relationship("User", foreign_keys=[customer_id], backref="customer_bookings")
    driver = db.relationship("User", foreign_keys=[driver_id], backref="driver_bookings")
    payment = db.relationship("Payment", backref="booking", uselist=False)
    ratings = db.relationship("Rating", backref="booking", lazy="dynamic")
    delivery = db.relationship("Delivery", backref="booking", uselist=False)

    # Invariant: booking cannot complete without payment
    def can_complete(self):
        return self.is_paid

    # Invariant: can only track if vehicle assigned
    def can_track(self):
        return self.vehicle_id is not None and self.status == "active"

    def activate_find_me(self):
        if self.status != "active":
            raise ValueError("Find Me is only available during an active trip.")
        self.find_me_active = True
        self.find_me_activated_at = datetime.utcnow()

    def generate_reference(self):
        import random
        import string
        prefix = "QL"
        suffix = "".join(random.choices(string.ascii_uppercase + string.digits, k=8))
        return f"{prefix}{suffix}"

    def to_dict(self):
        return {
            "id": self.id,
            "reference": self.reference,
            "customer_id": self.customer_id,
            "driver_id": self.driver_id,
            "vehicle_id": self.vehicle_id,
            "booking_type": self.booking_type,
            "ride_type": self.ride_type,
            "status": self.status,
            "is_advance": self.is_advance,
            "scheduled_at": self.scheduled_at.isoformat() if self.scheduled_at else None,
            "pickup_address": self.pickup_address,
            "pickup_lat": self.pickup_lat,
            "pickup_lng": self.pickup_lng,
            "dropoff_address": self.dropoff_address,
            "dropoff_lat": self.dropoff_lat,
            "dropoff_lng": self.dropoff_lng,
            "is_paid": self.is_paid,
            "payment_timing": self.payment_timing,
            "find_me_active": self.find_me_active,
            "created_at": self.created_at.isoformat(),
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
        }

    def __repr__(self):
        return f"<Booking {self.reference} [{self.booking_type}] - {self.status}>"


class Delivery(db.Model):
    __tablename__ = "deliveries"

    id = db.Column(db.Integer, primary_key=True)
    booking_id = db.Column(db.Integer, db.ForeignKey("bookings.id"), nullable=False, unique=True)

    # Item details
    item_description = db.Column(db.String(512), nullable=False)
    item_weight_kg = db.Column(db.Float, nullable=True)
    item_fragile = db.Column(db.Boolean, default=False)
    item_quantity = db.Column(db.Integer, default=1)

    # Recipient details
    recipient_name = db.Column(db.String(128), nullable=False)
    recipient_phone = db.Column(db.String(20), nullable=False)

    # Special instructions from customer to driver
    delivery_instructions = db.Column(db.Text, nullable=True)

    # Proof of delivery
    proof_photo_url = db.Column(db.String(512), nullable=True)
    proof_timestamp = db.Column(db.DateTime, nullable=True)
    recipient_confirmed = db.Column(db.Boolean, default=False)
    delivered_at = db.Column(db.DateTime, nullable=True)

    # Invariant: delivery is complete only if delivered_at is set
    @property
    def is_delivered(self):
        return self.delivered_at is not None

    def confirm_delivery(self, photo_url: str = None):
        self.delivered_at = datetime.utcnow()
        self.proof_timestamp = datetime.utcnow()
        self.recipient_confirmed = True
        if photo_url:
            self.proof_photo_url = photo_url

    def to_dict(self):
        return {
            "id": self.id,
            "booking_id": self.booking_id,
            "item_description": self.item_description,
            "item_weight_kg": self.item_weight_kg,
            "item_fragile": self.item_fragile,
            "item_quantity": self.item_quantity,
            "recipient_name": self.recipient_name,
            "recipient_phone": self.recipient_phone,
            "delivery_instructions": self.delivery_instructions,
            "proof_photo_url": self.proof_photo_url,
            "proof_timestamp": self.proof_timestamp.isoformat() if self.proof_timestamp else None,
            "recipient_confirmed": self.recipient_confirmed,
            "delivered_at": self.delivered_at.isoformat() if self.delivered_at else None,
            "is_delivered": self.is_delivered,
        }

    def __repr__(self):
        return f"<Delivery booking_id={self.booking_id} delivered={self.is_delivered}>"
