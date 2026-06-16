"""Admin blueprint."""
from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user

from app import db
from app.models.user import User
from app.models.booking import Booking
from app.models.vehicle import Vehicle
from app.models.other import Appeal, Notification
from app.services.admin_service import AdminService
from app.services.notification_service import NotificationService
from app.utils.decorators import admin_required

admin_bp = Blueprint("admin", __name__)


@admin_bp.route("/dashboard")
@admin_required
def dashboard():
    stats = AdminService.get_dashboard_stats()
    recent_bookings = Booking.query.order_by(Booking.created_at.desc()).limit(10).all()
    pending_appeals = Appeal.query.filter_by(status="pending").all()
    return render_template(
        "admin/dashboard.html",
        stats=stats,
        recent_bookings=recent_bookings,
        pending_appeals=pending_appeals,
    )


@admin_bp.route("/users")
@admin_required
def users():
    role_filter = request.args.get("role", "all")
    status_filter = request.args.get("status", "all")
    query = User.query
    if role_filter != "all":
        query = query.filter_by(role=role_filter)
    if status_filter != "all":
        query = query.filter_by(status=status_filter)
    users_list = query.order_by(User.created_at.desc()).all()
    return render_template("admin/users.html", users=users_list,
                           role_filter=role_filter, status_filter=status_filter)


@admin_bp.route("/users/<int:user_id>")
@admin_required
def user_detail(user_id):
    user = User.query.get_or_404(user_id)
    bookings = Booking.query.filter(
        (Booking.customer_id == user_id) | (Booking.driver_id == user_id)
    ).order_by(Booking.created_at.desc()).limit(20).all()
    appeals = Appeal.query.filter_by(user_id=user_id).all()
    return render_template("admin/user_detail.html", user=user,
                           bookings=bookings, appeals=appeals)


@admin_bp.route("/users/<int:user_id>/ban", methods=["POST"])
@admin_required
def ban_user(user_id):
    user = User.query.get_or_404(user_id)
    reason = request.form.get("reason", "Policy violation")
    try:
        AdminService.ban_account(user, current_user, reason)
        flash(f"{user.full_name} has been banned.", "warning")
    except PermissionError as e:
        flash(str(e), "danger")
    return redirect(url_for("admin.user_detail", user_id=user_id))


@admin_bp.route("/users/<int:user_id>/unban", methods=["POST"])
@admin_required
def unban_user(user_id):
    user = User.query.get_or_404(user_id)
    AdminService.unban_account(user, current_user)
    flash(f"{user.full_name}'s account has been reinstated.", "success")
    return redirect(url_for("admin.user_detail", user_id=user_id))


@admin_bp.route("/users/<int:user_id>/suspend", methods=["POST"])
@admin_required
def suspend_user(user_id):
    user = User.query.get_or_404(user_id)
    reason = request.form.get("reason", "Policy violation")
    days = int(request.form.get("days", 7))
    try:
        AdminService.suspend_account(user, current_user, reason, days)
        flash(f"{user.full_name} suspended for {days} days.", "warning")
    except PermissionError as e:
        flash(str(e), "danger")
    return redirect(url_for("admin.user_detail", user_id=user_id))


@admin_bp.route("/users/<int:user_id>/unsuspend", methods=["POST"])
@admin_required
def unsuspend_user(user_id):
    user = User.query.get_or_404(user_id)
    AdminService.unsuspend_account(user, current_user)
    flash(f"{user.full_name}'s suspension has been lifted.", "success")
    return redirect(url_for("admin.user_detail", user_id=user_id))


@admin_bp.route("/vehicles")
@admin_required
def vehicles():
    all_vehicles = Vehicle.query.order_by(Vehicle.created_at.desc()).all()
    return render_template("admin/vehicles.html", vehicles=all_vehicles)


@admin_bp.route("/vehicles/<int:vehicle_id>/verify", methods=["POST"])
@admin_required
def verify_vehicle(vehicle_id):
    vehicle = Vehicle.query.get_or_404(vehicle_id)
    vehicle.is_verified = True
    vehicle.status = "offline"
    db.session.commit()
    flash(f"Vehicle {vehicle.license_plate} verified.", "success")
    return redirect(url_for("admin.vehicles"))


@admin_bp.route("/appeals")
@admin_required
def appeals():
    all_appeals = Appeal.query.order_by(Appeal.created_at.desc()).all()
    return render_template("admin/appeals.html", appeals=all_appeals)


@admin_bp.route("/appeals/<int:appeal_id>/review", methods=["POST"])
@admin_required
def review_appeal(appeal_id):
    appeal = Appeal.query.get_or_404(appeal_id)
    decision = request.form.get("decision")
    response = request.form.get("response", "")
    try:
        AdminService.review_appeal(appeal, current_user, decision, response)
        flash(f"Appeal {decision}.", "success")
    except ValueError as e:
        flash(str(e), "danger")
    return redirect(url_for("admin.appeals"))


@admin_bp.route("/weather-alert", methods=["POST"])
@admin_required
def send_weather_alert():
    message = request.form.get("message", "")
    severity = request.form.get("severity", "moderate")
    if message:
        NotificationService.broadcast_weather_alert(message, severity)
        flash("Weather alert broadcasted to all users.", "success")
    else:
        flash("Alert message cannot be empty.", "danger")
    return redirect(url_for("admin.dashboard"))
