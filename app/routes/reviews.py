"""Reviews blueprint — two-way rating system."""
from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_required, current_user

from app import db
from app.models.booking import Booking
from app.models.other import Rating
from app.services.notification_service import NotificationService

reviews_bp = Blueprint("reviews", __name__)


@reviews_bp.route("/submit/<int:booking_id>", methods=["GET", "POST"])
@login_required
def submit_review(booking_id):
    booking = Booking.query.get_or_404(booking_id)

    if booking.status != "completed":
        flash("Reviews can only be submitted for completed bookings.", "warning")
        return redirect(url_for("bookings.detail", booking_id=booking_id))

    # Determine who is rating whom
    if current_user.role == "customer" and booking.customer_id == current_user.id:
        to_user_id = booking.driver_id
    elif current_user.role == "driver" and booking.driver_id == current_user.id:
        to_user_id = booking.customer_id
    else:
        flash("Access denied.", "danger")
        return redirect(url_for("main.dashboard"))

    if not to_user_id:
        flash("Cannot submit review: no counterpart found.", "warning")
        return redirect(url_for("bookings.detail", booking_id=booking_id))

    # Prevent duplicate reviews
    existing = Rating.query.filter_by(
        booking_id=booking_id, from_user_id=current_user.id
    ).first()
    if existing:
        flash("You have already submitted a review for this booking.", "info")
        return redirect(url_for("bookings.detail", booking_id=booking_id))

    if request.method == "POST":
        stars = int(request.form.get("stars", 5))
        comment = request.form.get("comment", "").strip()

        if not 1 <= stars <= 5:
            flash("Rating must be between 1 and 5 stars.", "danger")
            return render_template("shared/submit_review.html", booking=booking)

        rating = Rating(
            booking_id=booking_id,
            from_user_id=current_user.id,
            to_user_id=to_user_id,
            stars=stars,
            comment=comment,
        )
        db.session.add(rating)

        # Update rated user's average
        from app.models.user import User
        rated_user = User.query.get(to_user_id)
        if rated_user:
            rated_user.update_rating(stars)

        db.session.commit()

        NotificationService.create(
            user_id=to_user_id,
            title="New Review Received",
            message=f"You received a {stars}⭐ review for booking {booking.reference}."
                    + (f" Comment: {comment}" if comment else ""),
            notification_type="system",
            booking_id=booking_id,
        )
        flash("Review submitted! Thank you.", "success")
        return redirect(url_for("bookings.detail", booking_id=booking_id))

    return render_template("shared/submit_review.html", booking=booking)


@reviews_bp.route("/api/user/<int:user_id>")
@login_required
def api_user_reviews(user_id):
    ratings = Rating.query.filter_by(to_user_id=user_id).order_by(Rating.created_at.desc()).all()
    return jsonify([r.to_dict() for r in ratings])
