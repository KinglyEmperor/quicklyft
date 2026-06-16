"""Role-based access control decorators."""
from functools import wraps
from flask import redirect, url_for, flash, abort
from flask_login import current_user


def customer_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated:
            return redirect(url_for("auth.login"))
        if current_user.role != "customer":
            flash("Access denied: customers only.", "danger")
            return abort(403)
        return f(*args, **kwargs)
    return decorated


def driver_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated:
            return redirect(url_for("auth.login"))
        if current_user.role != "driver":
            flash("Access denied: drivers only.", "danger")
            return abort(403)
        return f(*args, **kwargs)
    return decorated


def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated:
            return redirect(url_for("auth.login"))
        if current_user.role != "admin":
            flash("Access denied: administrators only.", "danger")
            return abort(403)
        return f(*args, **kwargs)
    return decorated


def premium_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated:
            return redirect(url_for("auth.login"))
        if not current_user.is_premium:
            flash("This feature requires a Premium account.", "warning")
            return redirect(url_for("auth.upgrade_to_premium"))
        return f(*args, **kwargs)
    return decorated
