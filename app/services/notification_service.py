"""Notification Service — creates DB notifications and emits SocketIO events."""
from app import db, socketio
from app.models.other import Notification


class NotificationService:

    @staticmethod
    def create(user_id: int, title: str, message: str,
               notification_type: str = "system", booking_id: int = None) -> Notification:
        notif = Notification(
            user_id=user_id,
            title=title,
            message=message,
            notification_type=notification_type,
            related_booking_id=booking_id,
        )
        db.session.add(notif)
        db.session.commit()

        # Real-time push via SocketIO
        socketio.emit(
            "new_notification",
            notif.to_dict(),
            room=f"user_{user_id}",
        )
        return notif

    @staticmethod
    def mark_read(notification_id: int, user_id: int) -> bool:
        notif = Notification.query.filter_by(id=notification_id, user_id=user_id).first()
        if not notif:
            return False
        notif.is_read = True
        db.session.commit()
        return True

    @staticmethod
    def mark_all_read(user_id: int):
        Notification.query.filter_by(user_id=user_id, is_read=False).update({"is_read": True})
        db.session.commit()

    @staticmethod
    def get_user_notifications(user_id: int, limit: int = 50) -> list:
        return (
            Notification.query.filter_by(user_id=user_id)
            .order_by(Notification.created_at.desc())
            .limit(limit)
            .all()
        )

    @staticmethod
    def broadcast_weather_alert(alert_message: str, severity: str = "moderate"):
        """Broadcast weather alert to all active users."""
        from app.models.user import User
        active_users = User.query.filter_by(status="active").all()
        for user in active_users:
            NotificationService.create(
                user_id=user.id,
                title=f"⚠️ Weather Alert — {severity.capitalize()}",
                message=alert_message,
                notification_type="weather_alert",
            )

    @staticmethod
    def notify_deviation(booking_id: int, driver_id: int, customer_id: int):
        """Notify driver, customer, and admin of route deviation."""
        from app.models.user import User
        from app.models.booking import Booking

        booking = Booking.query.get(booking_id)
        msg = (f"Vehicle deviation detected on booking "
               f"{booking.reference if booking else booking_id}.")

        admins = User.query.filter_by(role="admin").all()
        targets = [driver_id, customer_id] + [a.id for a in admins]
        for uid in set(targets):
            NotificationService.create(
                user_id=uid,
                title="Route Deviation Detected",
                message=msg,
                notification_type="tracking_update",
                booking_id=booking_id,
            )
