from flask import Blueprint, render_template, redirect, url_for
from flask_login import login_required, current_user

from app.models.booking import Booking
from app.models.other import Notification

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
def index():
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))
    return render_template("shared/index.html")


@main_bp.route("/dashboard")
@login_required
def dashboard():
    if current_user.role == "admin":
        return redirect(url_for("admin.dashboard"))
    if current_user.role == "driver":
        return redirect(url_for("drivers.dashboard"))
    # Customer dashboard
    recent_bookings = (
        Booking.query.filter_by(customer_id=current_user.id)
        .order_by(Booking.created_at.desc())
        .limit(5)
        .all()
    )
    active_booking = Booking.query.filter_by(
        customer_id=current_user.id, status="active"
    ).first()
    return render_template(
        "customer/dashboard.html",
        recent_bookings=recent_bookings,
        active_booking=active_booking,
    )


@main_bp.app_errorhandler(403)
def forbidden(e):
    return render_template("shared/403.html"), 403


@main_bp.app_errorhandler(404)
def not_found(e):
    return render_template("shared/404.html"), 404


@main_bp.app_errorhandler(500)
def server_error(e):
    return render_template("shared/500.html"), 500
