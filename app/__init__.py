from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_jwt_extended import JWTManager
from flask_socketio import SocketIO
from flask_migrate import Migrate

from config import config

db = SQLAlchemy()
login_manager = LoginManager()
jwt = JWTManager()
socketio = SocketIO()
migrate = Migrate()


def create_app(config_name="default"):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config[config_name])

    # Extensions
    db.init_app(app)
    login_manager.init_app(app)
    jwt.init_app(app)
    socketio.init_app(app, cors_allowed_origins="*", async_mode="threading")
    migrate.init_app(app, db)

    login_manager.login_view = "auth.login"
    login_manager.login_message_category = "info"

    # Register blueprints
    from app.routes.auth import auth_bp
    from app.routes.bookings import bookings_bp
    from app.routes.delivery import delivery_bp
    from app.routes.payments import payments_bp
    from app.routes.tracking import tracking_bp
    from app.routes.routing import routing_bp
    from app.routes.drivers import drivers_bp
    from app.routes.admin import admin_bp
    from app.routes.notifications import notifications_bp
    from app.routes.reviews import reviews_bp
    from app.routes.main import main_bp

    app.register_blueprint(auth_bp, url_prefix="/auth")
    app.register_blueprint(bookings_bp, url_prefix="/bookings")
    app.register_blueprint(delivery_bp, url_prefix="/delivery")
    app.register_blueprint(payments_bp, url_prefix="/payments")
    app.register_blueprint(tracking_bp, url_prefix="/tracking")
    app.register_blueprint(routing_bp, url_prefix="/routing")
    app.register_blueprint(drivers_bp, url_prefix="/drivers")
    app.register_blueprint(admin_bp, url_prefix="/admin")
    app.register_blueprint(notifications_bp, url_prefix="/notifications")
    app.register_blueprint(reviews_bp, url_prefix="/reviews")
    app.register_blueprint(main_bp)

    # Register SocketIO events
    from app.routes import socket_events  # noqa: F401

    # User loader for Flask-Login
    from app.models.user import User

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    # JWT identity loader
    @jwt.user_identity_loader
    def user_identity_lookup(user):
        return user.id if hasattr(user, "id") else user

    @jwt.user_lookup_loader
    def user_lookup_callback(_jwt_header, jwt_data):
        identity = jwt_data["sub"]
        return User.query.get(identity)

    # Context processor — inject unread notification count globally
    @app.context_processor
    def inject_notifications():
        from flask_login import current_user
        from app.models.notification import Notification

        count = 0
        if current_user.is_authenticated:
            count = Notification.query.filter_by(
                user_id=current_user.id, is_read=False
            ).count()
        return dict(unread_notification_count=count)

    with app.app_context():
        db.create_all()

    return app
