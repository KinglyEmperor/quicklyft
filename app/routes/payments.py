"""Payments blueprint."""
from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_required, current_user

from app.models.booking import Booking
from app.models.other import Payment
from app.services.payment_service import PaymentService

payments_bp = Blueprint("payments", __name__)


@payments_bp.route("/checkout/<int:booking_id>", methods=["GET", "POST"])
@login_required
def checkout(booking_id):
    booking = Booking.query.get_or_404(booking_id)
    if current_user.role == "customer" and booking.customer_id != current_user.id:
        flash("Access denied.", "danger")
        return redirect(url_for("main.dashboard"))

    # If already paid, show receipt
    if booking.is_paid and booking.payment:
        return redirect(url_for("payments.receipt", payment_id=booking.payment.id))

    fare_data = PaymentService.calculate_fare(booking)

    if request.method == "POST":
        method = request.form.get("payment_method", "cash")
        loyalty_pts = int(request.form.get("loyalty_points", 0))
        try:
            payment = PaymentService.process_payment(
                booking=booking,
                method=method,
                customer=booking.customer,
                loyalty_points_to_use=loyalty_pts,
            )
            flash("Payment successful! ✅", "success")
            return redirect(url_for("payments.receipt", payment_id=payment.id))
        except ValueError as e:
            flash(str(e), "danger")

    return render_template(
        "customer/checkout.html",
        booking=booking,
        fare_data=fare_data,
        loyalty_points=current_user.loyalty_points if current_user.role == "customer" else 0,
    )


@payments_bp.route("/receipt/<int:payment_id>")
@login_required
def receipt(payment_id):
    payment = Payment.query.get_or_404(payment_id)
    booking = payment.booking
    if current_user.role == "customer" and booking.customer_id != current_user.id:
        flash("Access denied.", "danger")
        return redirect(url_for("main.dashboard"))
    receipt_data = PaymentService.get_receipt(payment)
    return render_template("customer/receipt.html", receipt=receipt_data, payment=payment, booking=booking)


@payments_bp.route("/api/fare/<int:booking_id>")
@login_required
def api_fare(booking_id):
    booking = Booking.query.get_or_404(booking_id)
    fare = PaymentService.calculate_fare(booking)
    return jsonify(fare)
