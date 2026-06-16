from datetime import datetime
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from app import db


class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    first_name = db.Column(db.String(64), nullable=False)
    last_name = db.Column(db.String(64), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    phone = db.Column(db.String(20), nullable=True)
    password_hash = db.Column(db.String(256), nullable=False)

    # Role: customer | driver | admin
    role = db.Column(db.String(20), nullable=False, default="customer")

    # Account type: standard | premium
    account_type = db.Column(db.String(20), nullable=False, default="standard")

    # Account status: active | suspended | banned
    status = db.Column(db.String(20), nullable=False, default="active")
    status_reason = db.Column(db.String(256), nullable=True)
    status_until = db.Column(db.DateTime, nullable=True)  # for suspensions

    # Emergency contact
    emergency_contact_name = db.Column(db.String(128), nullable=True)
    emergency_contact_phone = db.Column(db.String(20), nullable=True)

    # Loyalty points
    loyalty_points = db.Column(db.Integer, default=0)

    # Average rating
    average_rating = db.Column(db.Float, default=5.0)
    rating_count = db.Column(db.Integer, default=0)

    profile_photo = db.Column(db.String(256), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    notifications = db.relationship("Notification", backref="user", lazy="dynamic")
    appeals = db.relationship("Appeal", foreign_keys="Appeal.user_id", backref="user", lazy="dynamic")
    subscriptions = db.relationship("Subscription", backref="user", lazy="dynamic")

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}"

    @property
    def is_premium(self):
        return self.account_type == "premium"

    @property
    def is_active_account(self):
        if self.status == "banned":
            return False
        if self.status == "suspended":
            if self.status_until and datetime.utcnow() > self.status_until:
                # Auto-lift expired suspensions
                self.status = "active"
                db.session.commit()
                return True
            return False
        return True

    # Flask-Login override
    @property
    def is_active(self):
        return self.is_active_account

    def is_customer(self):
        return self.role == "customer"

    def is_driver(self):
        return self.role == "driver"

    def is_admin(self):
        return self.role == "admin"

    def update_rating(self, new_stars):
        total = self.average_rating * self.rating_count + new_stars
        self.rating_count += 1
        self.average_rating = round(total / self.rating_count, 2)

    def to_dict(self):
        return {
            "id": self.id,
            "full_name": self.full_name,
            "email": self.email,
            "phone": self.phone,
            "role": self.role,
            "account_type": self.account_type,
            "status": self.status,
            "loyalty_points": self.loyalty_points,
            "average_rating": self.average_rating,
            "created_at": self.created_at.isoformat(),
        }

    def __repr__(self):
        return f"<User {self.email} [{self.role}]>"
