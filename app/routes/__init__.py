from app.routes.auth import auth_bp
from app.routes.main import main_bp
from app.routes.bookings import bookings_bp
from app.routes.delivery import delivery_bp
from app.routes.payments import payments_bp
from app.routes.tracking import tracking_bp
from app.routes.routing import routing_bp
from app.routes.drivers import drivers_bp
from app.routes.admin import admin_bp
from app.routes.notifications import notifications_bp
from app.routes.reviews import reviews_bp

__all__ = [
    "auth_bp", "main_bp", "bookings_bp", "delivery_bp", "payments_bp",
    "tracking_bp", "routing_bp", "drivers_bp", "admin_bp",
    "notifications_bp", "reviews_bp",
]
