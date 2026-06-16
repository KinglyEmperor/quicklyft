"""Drivers blueprint."""
from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_required, current_user

from app import db
from app.models.booking import Booking
from app.models.vehicle import Vehicle
from app.services.booking_service import BookingService
from app.utils.decorators import driver_required

drivers_bp = Blueprint("drivers", __name__)


@drivers_bp.route("/dashboard")
@driver_required
def dashboard():
    vehicle = getattr(current_user, "vehicle", None)
    pending_requests = []
    active_booking = None
    completed_today = 0

    if vehicle:
        active_booking = Booking.query.filter(
            Booking.driver_id == current_user.id,
            Booking.status.in_(["driver_assigned", "active"]),
        ).first()

        from datetime import datetime, date
        today_start = datetime.combine(date.today(), datetime.min.time())
        completed_today = Booking.query.filter(
            Booking.driver_id == current_user.id,
            Booking.status == "completed",
            Booking.completed_at >= today_start,
        ).count()

        if current_user.is_premium:
            pending_requests = Booking.query.filter_by(status="pending").limit(10).all()
        else:
            pending_requests = Booking.query.filter_by(
                status="pending", driver_id=None
            ).limit(5).all()

    return render_template(
        "driver/dashboard.html",
        vehicle=vehicle,
        active_booking=active_booking,
        pending_requests=pending_requests,
        completed_today=completed_today,
    )


@drivers_bp.route("/vehicle/register", methods=["GET", "POST"])
@driver_required
def register_vehicle():
    if hasattr(current_user, "vehicle") and current_user.vehicle:
        flash("You already have a registered vehicle.", "info")
        return redirect(url_for("drivers.dashboard"))

    if request.method == "POST":
        f = request.form
        vehicle = Vehicle(
            driver_id=current_user.id,
            license_plate=f["license_plate"].upper().strip(),
            make=f["make"].strip(),
            model=f["model"].strip(),
            year=int(f["year"]),
            color=f["color"].strip(),
            capacity=int(f.get("capacity", 4)),
            vehicle_type=f.get("vehicle_type", "ride_hailing"),
            status="offline",
            is_verified=False,
        )
        db.session.add(vehicle)
        db.session.commit()
        flash("Vehicle registered! Pending admin verification.", "success")
        return redirect(url_for("drivers.dashboard"))

    return render_template("driver/register_vehicle.html")


@drivers_bp.route("/vehicle/status", methods=["POST"])
@driver_required
def update_vehicle_status():
    vehicle = getattr(current_user, "vehicle", None)
    if not vehicle:
        flash("No vehicle registered.", "danger")
        return redirect(url_for("drivers.dashboard"))

    new_status = request.form.get("status")
    try:
        vehicle.set_status(new_status)
        db.session.commit()
        flash(f"Vehicle status updated to: {new_status.replace('_', ' ').title()}", "success")
    except ValueError as e:
        flash(str(e), "danger")
    return redirect(url_for("drivers.dashboard"))


@drivers_bp.route("/booking/<int:booking_id>/accept", methods=["POST"])
@driver_required
def accept_booking(booking_id):
    booking = Booking.query.get_or_404(booking_id)
    vehicle = getattr(current_user, "vehicle", None)

    if not vehicle or not vehicle.is_verified:
        flash("Your vehicle must be verified to accept bookings.", "danger")
        return redirect(url_for("drivers.dashboard"))

    if booking.status != "pending":
        flash("This booking is no longer available.", "warning")
        return redirect(url_for("drivers.dashboard"))

    # Premium driver: show passenger info before accepting
    if current_user.is_premium:
        customer = booking.customer
        # Show passenger rating and payment info (REQ-20)
        passenger_info = {
            "rating": customer.average_rating if customer else "N/A",
            "payment_method": booking.payment.method if booking.payment else "Not yet selected",
        }
    else:
        passenger_info = None

    booking.driver_id = current_user.id
    booking.vehicle_id = vehicle.id
    booking.status = "driver_assigned"
    vehicle.set_status("reserved")
    db.session.commit()

    flash(f"Booking {booking.reference} accepted!", "success")
    return redirect(url_for("drivers.trip_detail", booking_id=booking.id))


@drivers_bp.route("/booking/<int:booking_id>/start", methods=["POST"])
@driver_required
def start_ride(booking_id):
    booking = Booking.query.get_or_404(booking_id)
    try:
        BookingService.start_ride(booking, current_user)
        flash("Ride started! GPS tracking is now active.", "success")
    except (ValueError, PermissionError) as e:
        flash(str(e), "danger")
    return redirect(url_for("drivers.trip_detail", booking_id=booking_id))


@drivers_bp.route("/booking/<int:booking_id>/complete", methods=["POST"])
@driver_required
def complete_ride(booking_id):
    booking = Booking.query.get_or_404(booking_id)
    try:
        BookingService.complete_booking(booking, current_user)
        flash("Trip completed! Thank you.", "success")
    except (ValueError, PermissionError) as e:
        flash(str(e), "danger")
    return redirect(url_for("drivers.dashboard"))


@drivers_bp.route("/booking/<int:booking_id>")
@driver_required
def trip_detail(booking_id):
    booking = Booking.query.get_or_404(booking_id)
    return render_template("driver/trip_detail.html", booking=booking)


@drivers_bp.route("/passenger-load")
@driver_required
def passenger_load():
    """REQ-18: Premium bus/taxi drivers only."""
    if not current_user.is_premium:
        flash("Passenger load prediction is a Premium driver feature.", "warning")
        return redirect(url_for("drivers.dashboard"))
    vehicle = getattr(current_user, "vehicle", None)
    if vehicle and vehicle.vehicle_type not in ("taxi", "jutc", "coaster_bus", "mini_bus"):
        flash("Passenger load is only available for bus and taxi drivers.", "info")
        return redirect(url_for("drivers.dashboard"))

    # Simulate demand data
    demand_data = [
        {"route": "Kingston → Spanish Town", "demand": "High", "peak_time": "7:00–9:00 AM"},
        {"route": "Half Way Tree → New Kingston", "demand": "Moderate", "peak_time": "5:00–7:00 PM"},
        {"route": "Portmore → Kingston", "demand": "High", "peak_time": "6:30–8:30 AM"},
    ]
    return render_template("driver/passenger_load.html", demand_data=demand_data)
