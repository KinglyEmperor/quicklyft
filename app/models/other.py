from datetime import datetime
from app import db


class Payment(db.Model):
    __tablename__ = "payments"

    id = db.Column(db.Integer, primary_key=True)
    booking_id = db.Column(db.Integer, db.ForeignKey("bookings.id"), nullable=False, unique=True)

    # Method: cash | card | loyalty_points
    method = db.Column(db.String(20), nullable=False)

    base_fare = db.Column(db.Float, nullable=False, default=0.0)
    distance_fare = db.Column(db.Float, nullable=False, default=0.0)
    service_fee = db.Column(db.Float, nullable=False, default=0.0)
    discount = db.Column(db.Float, nullable=False, default=0.0)
    total_amount = db.Column(db.Float, nullable=False, default=0.0)

    currency = db.Column(db.String(5), default="JMD")

    # Status: pending | completed | failed | refunded
    status = db.Column(db.String(20), nullable=False, default="pending")

    stripe_payment_intent_id = db.Column(db.String(128), nullable=True)
    receipt_url = db.Column(db.String(512), nullable=True)

    loyalty_points_used = db.Column(db.Integer, default=0)
    loyalty_points_earned = db.Column(db.Integer, default=0)

    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    completed_at = db.Column(db.DateTime, nullable=True)

    def compute_total(self):
        # Invariant: service fee >= 0
        self.service_fee = max(0.0, self.service_fee)
        self.total_amount = round(
            self.base_fare + self.distance_fare + self.service_fee - self.discount, 2
        )

    def to_dict(self):
        return {
            "id": self.id,
            "booking_id": self.booking_id,
            "method": self.method,
            "base_fare": self.base_fare,
            "distance_fare": self.distance_fare,
            "service_fee": self.service_fee,
            "discount": self.discount,
            "total_amount": self.total_amount,
            "currency": self.currency,
            "status": self.status,
            "loyalty_points_used": self.loyalty_points_used,
            "loyalty_points_earned": self.loyalty_points_earned,
            "receipt_url": self.receipt_url,
            "created_at": self.created_at.isoformat(),
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
        }

    def __repr__(self):
        return f"<Payment booking={self.booking_id} {self.total_amount} {self.currency} [{self.status}]>"


class Rating(db.Model):
    __tablename__ = "ratings"

    id = db.Column(db.Integer, primary_key=True)
    booking_id = db.Column(db.Integer, db.ForeignKey("bookings.id"), nullable=False)
    from_user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    to_user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)

    stars = db.Column(db.Integer, nullable=False)  # 1–5
    comment = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    from_user = db.relationship("User", foreign_keys=[from_user_id], backref="ratings_given")
    to_user = db.relationship("User", foreign_keys=[to_user_id], backref="ratings_received")

    def to_dict(self):
        return {
            "id": self.id,
            "booking_id": self.booking_id,
            "from_user_id": self.from_user_id,
            "to_user_id": self.to_user_id,
            "stars": self.stars,
            "comment": self.comment,
            "created_at": self.created_at.isoformat(),
        }

    def __repr__(self):
        return f"<Rating {self.stars}★ from={self.from_user_id} to={self.to_user_id}>"


class Notification(db.Model):
    __tablename__ = "notifications"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)

    title = db.Column(db.String(128), nullable=False)
    message = db.Column(db.Text, nullable=False)

    # Type: booking_update | weather_alert | tracking_update | delivery_update | system | emergency
    notification_type = db.Column(db.String(30), nullable=False, default="system")

    related_booking_id = db.Column(db.Integer, db.ForeignKey("bookings.id"), nullable=True)
    is_read = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "title": self.title,
            "message": self.message,
            "notification_type": self.notification_type,
            "related_booking_id": self.related_booking_id,
            "is_read": self.is_read,
            "created_at": self.created_at.isoformat(),
        }

    def __repr__(self):
        return f"<Notification [{self.notification_type}] user={self.user_id} read={self.is_read}>"


class Appeal(db.Model):
    __tablename__ = "appeals"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)

    subject = db.Column(db.String(200), nullable=False)
    reason = db.Column(db.Text, nullable=False)

    # Status: pending | approved | rejected
    status = db.Column(db.String(20), nullable=False, default="pending")
    admin_response = db.Column(db.Text, nullable=True)
    reviewed_by_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    reviewed_at = db.Column(db.DateTime, nullable=True)

    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    reviewed_by = db.relationship("User", foreign_keys=[reviewed_by_id], backref="reviewed_appeals")

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "subject": self.subject,
            "reason": self.reason,
            "status": self.status,
            "admin_response": self.admin_response,
            "created_at": self.created_at.isoformat(),
            "reviewed_at": self.reviewed_at.isoformat() if self.reviewed_at else None,
        }

    def __repr__(self):
        return f"<Appeal user={self.user_id} [{self.status}]>"


class Terminal(db.Model):
    __tablename__ = "terminals"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(128), nullable=False)
    address = db.Column(db.String(256), nullable=False)
    lat = db.Column(db.Float, nullable=False)
    lng = db.Column(db.Float, nullable=False)

    # Type: bus_stop | taxi_rank | park | jutc_terminal
    terminal_type = db.Column(db.String(30), nullable=False, default="bus_stop")

    parish = db.Column(db.String(64), nullable=True)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "address": self.address,
            "lat": self.lat,
            "lng": self.lng,
            "terminal_type": self.terminal_type,
            "parish": self.parish,
            "is_active": self.is_active,
        }

    def __repr__(self):
        return f"<Terminal {self.name} [{self.terminal_type}]>"


class Subscription(db.Model):
    __tablename__ = "subscriptions"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)

    # Type: standard | premium
    subscription_type = db.Column(db.String(20), nullable=False, default="standard")

    monthly_fee = db.Column(db.Float, default=0.0)
    start_date = db.Column(db.DateTime, default=datetime.utcnow)
    expiry_date = db.Column(db.DateTime, nullable=True)

    is_active = db.Column(db.Boolean, default=True)
    stripe_subscription_id = db.Column(db.String(128), nullable=True)

    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    @property
    def is_valid(self):
        if not self.is_active:
            return False
        if self.expiry_date and datetime.utcnow() > self.expiry_date:
            return False
        return True

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "subscription_type": self.subscription_type,
            "monthly_fee": self.monthly_fee,
            "start_date": self.start_date.isoformat(),
            "expiry_date": self.expiry_date.isoformat() if self.expiry_date else None,
            "is_active": self.is_active,
            "is_valid": self.is_valid,
        }

    def __repr__(self):
        return f"<Subscription user={self.user_id} [{self.subscription_type}] valid={self.is_valid}>"
