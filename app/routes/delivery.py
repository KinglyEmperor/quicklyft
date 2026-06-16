"""Delivery blueprint."""
from datetime import datetime
from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_required, current_user

from app.models.booking import Booking, Delivery
from app.services.booking_service import BookingService
from app.utils.decorators import customer_required, driver_required

delivery_bp = Blueprint("delivery", __name__)


@delivery_bp.route("/")
@login_required
def list_deliveries():
    if current_user.role == "customer":
        bookings = (Booking.query.filter_by(customer_id=current_user.id, booking_type="delivery")
                    .order_by(Booking.created_at.desc()).all())
    elif current_user.role == "driver":
        bookings = (Booking.query.filter_by(driver_id=current_user.id, booking_type="delivery")
                    .order_by(Booking.created_at.desc()).all())
    else:
        bookings = Booking.query.filter_by(booking_type="delivery").order_by(Booking.created_at.desc()).all()
    return render_template("customer/deliveries.html", bookings=bookings)


@delivery_bp.route("/new", methods=["GET", "POST"])
@customer_required
def new_delivery():
    if request.method == "POST":
        try:
            f = request.form
            scheduled_at = None
            is_advance = f.get("is_advance") == "true"
            if is_advance and f.get("scheduled_at"):
                scheduled_at = datetime.fromisoformat(f["scheduled_at"])

            booking = BookingService.create_delivery_booking(
                customer=current_user,
                pickup_address=f["pickup_address"],
                pickup_lat=float(f["pickup_lat"]),
                pickup_lng=float(f["pickup_lng"]),
                dropoff_address=f["dropoff_address"],
                dropoff_lat=float(f["dropoff_lat"]),
                dropoff_lng=float(f["dropoff_lng"]),
                item_description=f["item_description"],
                recipient_name=f["recipient_name"],
                recipient_phone=f["recipient_phone"],
                delivery_instructions=f.get("delivery_instructions"),
                item_weight_kg=float(f["item_weight_kg"]) if f.get("item_weight_kg") else None,
                item_fragile=f.get("item_fragile") == "on",
                item_quantity=int(f.get("item_quantity", 1)),
                is_advance=is_advance,
                scheduled_at=scheduled_at,
            )
            flash(f"Delivery {booking.reference} created!", "success")
            return redirect(url_for("bookings.detail", booking_id=booking.id))
        except (ValueError, PermissionError) as e:
            flash(str(e), "danger")
    return render_template("customer/new_delivery.html")


@delivery_bp.route("/<int:booking_id>/proof")
@login_required
def delivery_proof(booking_id):
    booking = Booking.query.get_or_404(booking_id)
    if current_user.role == "customer" and booking.customer_id != current_user.id:
        flash("Access denied.", "danger")
        return redirect(url_for("delivery.list_deliveries"))
    delivery = booking.delivery
    if not delivery:
        flash("No delivery record found.", "danger")
        return redirect(url_for("delivery.list_deliveries"))
    return render_template("customer/delivery_proof.html", booking=booking, delivery=delivery)


@delivery_bp.route("/<int:booking_id>/confirm", methods=["POST"])
@driver_required
def confirm_delivery(booking_id):
    booking = Booking.query.get_or_404(booking_id)
    if booking.driver_id != current_user.id:
        flash("Access denied.", "danger")
        return redirect(url_for("drivers.dashboard"))
    delivery = booking.delivery
    if not delivery:
        flash("No delivery record.", "danger")
        return redirect(url_for("drivers.dashboard"))

    photo_url = request.form.get("photo_url", f"/static/images/proof_{booking.reference}.jpg")
    delivery.confirm_delivery(photo_url)

    from app import db
    booking.is_paid = True  # For after-delivery payment flow, trigger payment page
    db.session.commit()

    flash("Delivery confirmed. Please collect payment.", "success")
    return redirect(url_for("payments.checkout", booking_id=booking.id))
