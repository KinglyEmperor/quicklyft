"""Tracking blueprint — live map and GPS updates."""
import json
from flask import Blueprint, render_template, jsonify, request, flash, redirect, url_for
from flask_login import login_required, current_user

from app import db
from app.models.booking import Booking
from app.models.vehicle import Vehicle
from app.utils.routing import is_vehicle_deviated
from app.services.notification_service import NotificationService

tracking_bp = Blueprint("tracking", __name__)


@tracking_bp.route("/<int:booking_id>")
@login_required
def live_map(booking_id):
    booking = Booking.query.get_or_404(booking_id)
    if current_user.role == "customer" and booking.customer_id != current_user.id:
        flash("Access denied.", "danger")
        return redirect(url_for("main.dashboard"))
    if not booking.can_track():
        flash("This booking cannot be tracked yet.", "info")
        return redirect(url_for("bookings.detail", booking_id=booking_id))
    return render_template("customer/live_map.html", booking=booking)


@tracking_bp.route("/api/vehicle/<int:vehicle_id>/location")
@login_required
def vehicle_location(vehicle_id):
    vehicle = Vehicle.query.get_or_404(vehicle_id)
    return jsonify({
        "vehicle_id": vehicle.id,
        "lat": vehicle.current_lat,
        "lng": vehicle.current_lng,
        "status": vehicle.status,
        "last_update": vehicle.last_location_update.isoformat() if vehicle.last_location_update else None,
    })


@tracking_bp.route("/api/vehicle/<int:vehicle_id>/update", methods=["POST"])
@login_required
def update_location(vehicle_id):
    """Driver updates their vehicle's GPS position."""
    if current_user.role != "driver":
        return jsonify({"error": "Drivers only"}), 403
    vehicle = Vehicle.query.get_or_404(vehicle_id)
    if vehicle.driver_id != current_user.id:
        return jsonify({"error": "Not your vehicle"}), 403

    data = request.get_json()
    lat = data.get("lat")
    lng = data.get("lng")
    if lat is None or lng is None:
        return jsonify({"error": "lat and lng required"}), 400

    vehicle.update_location(lat, lng)

    # Check for route deviation on active booking
    active_booking = Booking.query.filter_by(
        vehicle_id=vehicle.id, status="active"
    ).first()
    if active_booking and active_booking.route and active_booking.route.polyline:
        polyline = json.loads(active_booking.route.polyline)
        deviated = is_vehicle_deviated(lat, lng, polyline)
        if deviated and not active_booking.deviation_detected:
            from datetime import datetime
            active_booking.deviation_detected = True
            active_booking.deviation_at = datetime.utcnow()
            NotificationService.notify_deviation(
                active_booking.id, current_user.id, active_booking.customer_id
            )

    db.session.commit()

    # Emit real-time update via SocketIO
    from app import socketio
    socketio.emit(
        "vehicle_location",
        {"vehicle_id": vehicle.id, "lat": lat, "lng": lng},
        room=f"booking_{active_booking.id}" if active_booking else None,
    )
    return jsonify({"status": "updated"})
