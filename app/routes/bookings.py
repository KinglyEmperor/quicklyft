from datetime import datetime
from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_required, current_user

from app.models.booking import Booking
from app.services.booking_service import BookingService
from app.utils.decorators import customer_required

bookings_bp = Blueprint("bookings", __name__)


@bookings_bp.route("/")
@login_required
def history():
    if current_user.role == "customer":
        bookings = (
            Booking.query.filter_by(customer_id=current_user.id)
            .order_by(Booking.created_at.desc())
            .all()
        )
    elif current_user.role == "driver":
        bookings = (
            Booking.query.filter_by(driver_id=current_user.id)
            .order_by(Booking.created_at.desc())
            .all()
        )
    else:
        bookings = Booking.query.order_by(Booking.created_at.desc()).all()
    return render_template("customer/booking_history.html", bookings=bookings)


@bookings_bp.route("/new", methods=["GET", "POST"])
@customer_required
def new_booking():
    if request.method == "POST":
        try:
            pickup_address = request.form["pickup_address"]
            pickup_lat = float(request.form["pickup_lat"])
            pickup_lng = float(request.form["pickup_lng"])
            dropoff_address = request.form["dropoff_address"]
            dropoff_lat = float(request.form["dropoff_lat"])
            dropoff_lng = float(request.form["dropoff_lng"])
            ride_type = request.form.get("ride_type", "uberx")
            is_advance = request.form.get("is_advance") == "true"
            payment_timing = request.form.get("payment_timing", "before")
            scheduled_at = None
            if is_advance:
                sched_str = request.form.get("scheduled_at")
                if sched_str:
                    scheduled_at = datetime.fromisoformat(sched_str)

            booking = BookingService.create_ride_booking(
                customer=current_user,
                pickup_address=pickup_address,
                pickup_lat=pickup_lat,
                pickup_lng=pickup_lng,
                dropoff_address=dropoff_address,
                dropoff_lat=dropoff_lat,
                dropoff_lng=dropoff_lng,
                ride_type=ride_type,
                is_advance=is_advance,
                scheduled_at=scheduled_at,
                payment_timing=payment_timing,
            )
            flash(f"Booking {booking.reference} created successfully!", "success")

            if payment_timing == "before":
                return redirect(url_for("payments.checkout", booking_id=booking.id))
            return redirect(url_for("bookings.detail", booking_id=booking.id))

        except (ValueError, PermissionError) as e:
            flash(str(e), "danger")
        except Exception as e:
            flash(f"An error occurred: {str(e)}", "danger")

    return render_template("customer/new_booking.html")


@bookings_bp.route("/<int:booking_id>")
@login_required
def detail(booking_id):
    booking = Booking.query.get_or_404(booking_id)
    # Only allow owner, driver, or admin
    if (current_user.role == "customer" and booking.customer_id != current_user.id) or \
       (current_user.role == "driver" and booking.driver_id != current_user.id):
        flash("Access denied.", "danger")
        return redirect(url_for("bookings.history"))
    return render_template("customer/booking_detail.html", booking=booking)


@bookings_bp.route("/<int:booking_id>/cancel", methods=["POST"])
@login_required
def cancel(booking_id):
    booking = Booking.query.get_or_404(booking_id)
    if current_user.role == "customer" and booking.customer_id != current_user.id:
        flash("Access denied.", "danger")
        return redirect(url_for("bookings.history"))
    try:
        reason = request.form.get("reason", "Cancelled by user")
        BookingService.cancel_booking(booking, current_user, reason)
        flash("Booking cancelled.", "info")
    except ValueError as e:
        flash(str(e), "danger")
    return redirect(url_for("bookings.history"))


@bookings_bp.route("/<int:booking_id>/find-me", methods=["POST"])
@customer_required
def find_me(booking_id):
    booking = Booking.query.get_or_404(booking_id)
    try:
        BookingService.activate_find_me(booking, current_user)
        flash("🚨 Find Me activated. Emergency contacts have been notified.", "warning")
    except (ValueError, PermissionError) as e:
        flash(str(e), "danger")
    return redirect(url_for("bookings.detail", booking_id=booking_id))


# --- API ---
@bookings_bp.route("/api/list")
@login_required
def api_list():
    if current_user.role == "customer":
        blist = Booking.query.filter_by(customer_id=current_user.id).all()
    elif current_user.role == "driver":
        blist = Booking.query.filter_by(driver_id=current_user.id).all()
    else:
        blist = Booking.query.all()
    return jsonify([b.to_dict() for b in blist])
