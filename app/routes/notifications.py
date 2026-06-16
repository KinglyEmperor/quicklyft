"""Notifications blueprint."""
from flask import Blueprint, render_template, jsonify, request, redirect, url_for
from flask_login import login_required, current_user
from app.models.other import Notification
from app.services.notification_service import NotificationService

notifications_bp = Blueprint("notifications", __name__)


@notifications_bp.route("/")
@login_required
def list_notifications():
    notifs = NotificationService.get_user_notifications(current_user.id)
    return render_template("shared/notifications.html", notifications=notifs)


@notifications_bp.route("/<int:notif_id>/read", methods=["POST"])
@login_required
def mark_read(notif_id):
    NotificationService.mark_read(notif_id, current_user.id)
    return redirect(url_for("notifications.list_notifications"))


@notifications_bp.route("/read-all", methods=["POST"])
@login_required
def mark_all_read():
    NotificationService.mark_all_read(current_user.id)
    return redirect(url_for("notifications.list_notifications"))


@notifications_bp.route("/api/list")
@login_required
def api_list():
    notifs = NotificationService.get_user_notifications(current_user.id, limit=20)
    return jsonify([n.to_dict() for n in notifs])


@notifications_bp.route("/api/unread-count")
@login_required
def api_unread_count():
    count = Notification.query.filter_by(user_id=current_user.id, is_read=False).count()
    return jsonify({"count": count})
