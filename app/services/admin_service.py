"""Admin Service — account management, appeals, user oversight."""
from datetime import datetime, timedelta

from app import db
from app.models.user import User
from app.models.other import Appeal
from app.services.notification_service import NotificationService


class AdminService:

    @staticmethod
    def ban_account(target_user: User, admin: User, reason: str):
        if target_user.role == "admin":
            raise PermissionError("Cannot ban another admin.")
        target_user.status = "banned"
        target_user.status_reason = reason
        db.session.commit()
        NotificationService.create(
            user_id=target_user.id,
            title="Account Banned",
            message=f"Your account has been banned. Reason: {reason}. "
                    f"You may submit an appeal through the platform.",
            notification_type="system",
        )

    @staticmethod
    def unban_account(target_user: User, admin: User):
        target_user.status = "active"
        target_user.status_reason = None
        target_user.status_until = None
        db.session.commit()
        NotificationService.create(
            user_id=target_user.id,
            title="Account Reinstated",
            message="Your account ban has been lifted. You can log in again.",
            notification_type="system",
        )

    @staticmethod
    def suspend_account(target_user: User, admin: User, reason: str, days: int):
        if target_user.role == "admin":
            raise PermissionError("Cannot suspend another admin.")
        target_user.status = "suspended"
        target_user.status_reason = reason
        target_user.status_until = datetime.utcnow() + timedelta(days=days)
        db.session.commit()
        NotificationService.create(
            user_id=target_user.id,
            title="Account Suspended",
            message=f"Your account has been suspended for {days} day(s). "
                    f"Reason: {reason}. You may submit an appeal.",
            notification_type="system",
        )

    @staticmethod
    def unsuspend_account(target_user: User, admin: User):
        target_user.status = "active"
        target_user.status_reason = None
        target_user.status_until = None
        db.session.commit()
        NotificationService.create(
            user_id=target_user.id,
            title="Suspension Lifted",
            message="Your suspension has been removed. Welcome back to QuickLyft!",
            notification_type="system",
        )

    @staticmethod
    def review_appeal(appeal: Appeal, admin: User, decision: str, response: str) -> Appeal:
        """decision: 'approved' | 'rejected'"""
        if decision not in ("approved", "rejected"):
            raise ValueError("Decision must be 'approved' or 'rejected'.")
        appeal.status = decision
        appeal.admin_response = response
        appeal.reviewed_by_id = admin.id
        appeal.reviewed_at = datetime.utcnow()
        db.session.commit()

        if decision == "approved":
            user = User.query.get(appeal.user_id)
            if user:
                AdminService.unban_account(user, admin)

        NotificationService.create(
            user_id=appeal.user_id,
            title=f"Appeal {decision.capitalize()}",
            message=f"Your appeal has been {decision}. Admin notes: {response}",
            notification_type="system",
        )
        return appeal

    @staticmethod
    def get_dashboard_stats() -> dict:
        from app.models.booking import Booking
        from app.models.other import Payment

        total_bookings = Booking.query.count()
        active_trips = Booking.query.filter_by(status="active").count()
        total_customers = User.query.filter_by(role="customer").count()
        total_drivers = User.query.filter_by(role="driver").count()

        revenue_result = db.session.query(
            db.func.sum(Payment.total_amount)
        ).filter_by(status="completed").scalar()
        total_revenue = round(revenue_result or 0.0, 2)

        pending_appeals = Appeal.query.filter_by(status="pending").count()

        return {
            "total_bookings": total_bookings,
            "active_trips": active_trips,
            "total_customers": total_customers,
            "total_drivers": total_drivers,
            "total_revenue_jmd": total_revenue,
            "pending_appeals": pending_appeals,
        }
