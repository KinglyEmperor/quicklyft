"""SocketIO event handlers for real-time features."""
from flask_login import current_user
from flask_socketio import join_room, leave_room, emit
from app import socketio


@socketio.on("connect")
def handle_connect():
    if current_user.is_authenticated:
        join_room(f"user_{current_user.id}")
        emit("connected", {"user_id": current_user.id})


@socketio.on("disconnect")
def handle_disconnect():
    if current_user.is_authenticated:
        leave_room(f"user_{current_user.id}")


@socketio.on("join_booking_room")
def handle_join_booking(data):
    booking_id = data.get("booking_id")
    if booking_id:
        join_room(f"booking_{booking_id}")
        emit("joined_booking", {"booking_id": booking_id})


@socketio.on("leave_booking_room")
def handle_leave_booking(data):
    booking_id = data.get("booking_id")
    if booking_id:
        leave_room(f"booking_{booking_id}")


@socketio.on("driver_location_update")
def handle_driver_location(data):
    """Driver pushes location; broadcast to all watchers of this booking."""
    booking_id = data.get("booking_id")
    lat = data.get("lat")
    lng = data.get("lng")
    if booking_id and lat and lng:
        emit(
            "vehicle_location",
            {"booking_id": booking_id, "lat": lat, "lng": lng},
            room=f"booking_{booking_id}",
            include_self=False,
        )
