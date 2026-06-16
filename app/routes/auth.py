from datetime import datetime, timedelta
from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_user, logout_user, login_required, current_user
from flask_jwt_extended import create_access_token, set_access_cookies, unset_jwt_cookies

from app import db
from app.models.user import User
from app.models.other import Subscription
from app.services.notification_service import NotificationService

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))

    if request.method == "POST":
        data = request.form
        first_name = data.get("first_name", "").strip()
        last_name = data.get("last_name", "").strip()
        email = data.get("email", "").strip().lower()
        phone = data.get("phone", "").strip()
        password = data.get("password", "")
        confirm = data.get("confirm_password", "")
        role = data.get("role", "customer")
        account_type = data.get("account_type", "standard")

        # Validation
        if not all([first_name, last_name, email, password]):
            flash("All required fields must be filled.", "danger")
            return render_template("auth/register.html")
        if password != confirm:
            flash("Passwords do not match.", "danger")
            return render_template("auth/register.html")
        if len(password) < 8:
            flash("Password must be at least 8 characters.", "danger")
            return render_template("auth/register.html")
        if role not in ("customer", "driver"):
            flash("Invalid role selected.", "danger")
            return render_template("auth/register.html")
        if User.query.filter_by(email=email).first():
            flash("An account with this email already exists.", "danger")
            return render_template("auth/register.html")

        user = User(
            first_name=first_name,
            last_name=last_name,
            email=email,
            phone=phone,
            role=role,
            account_type=account_type,
        )
        user.set_password(password)
        db.session.add(user)
        db.session.flush()

        # Create subscription record
        sub = Subscription(
            user_id=user.id,
            subscription_type=account_type,
            monthly_fee=1500.0 if account_type == "premium" else 0.0,
            start_date=datetime.utcnow(),
            expiry_date=datetime.utcnow() + timedelta(days=30) if account_type == "premium" else None,
        )
        db.session.add(sub)
        db.session.commit()

        NotificationService.create(
            user_id=user.id,
            title="Welcome to QuickLyft!",
            message=f"Hi {first_name}, your account has been created successfully. "
                    f"Start booking rides or deliveries today!",
            notification_type="system",
        )

        login_user(user)
        flash(f"Welcome to QuickLyft, {first_name}!", "success")
        return redirect(url_for("main.dashboard"))

    return render_template("auth/register.html")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        remember = request.form.get("remember_me") == "on"

        user = User.query.filter_by(email=email).first()

        if not user or not user.check_password(password):
            flash("Invalid email or password.", "danger")
            return render_template("auth/login.html")

        if user.status == "banned":
            flash("Your account has been banned. Please submit an appeal if you believe this is an error.", "danger")
            return render_template("auth/login.html")

        if user.status == "suspended":
            if user.status_until and datetime.utcnow() < user.status_until:
                flash(f"Your account is suspended until {user.status_until.strftime('%d %b %Y %H:%M')} UTC. "
                      f"Reason: {user.status_reason}", "warning")
                return render_template("auth/login.html")
            else:
                # Auto-lift
                user.status = "active"
                db.session.commit()

        login_user(user, remember=remember)

        # Set JWT cookie for API calls
        token = create_access_token(identity=user)
        response = redirect(url_for("main.dashboard"))
        set_access_cookies(response, token)
        return response

    return render_template("auth/login.html")


@auth_bp.route("/logout")
@login_required
def logout():
    logout_user()
    response = redirect(url_for("auth.login"))
    unset_jwt_cookies(response)
    flash("You have been logged out.", "info")
    return response


@auth_bp.route("/upgrade", methods=["GET", "POST"])
@login_required
def upgrade_to_premium():
    if current_user.is_premium:
        flash("You already have a Premium account.", "info")
        return redirect(url_for("main.dashboard"))

    if request.method == "POST":
        # Mock Stripe payment
        stripe_token = request.form.get("stripe_token", "tok_mock")

        # In production, charge via Stripe
        # stripe.Charge.create(amount=150000, currency="jmd", source=stripe_token)

        current_user.account_type = "premium"

        # Update or create subscription
        sub = Subscription.query.filter_by(user_id=current_user.id, is_active=True).first()
        if sub:
            sub.subscription_type = "premium"
            sub.monthly_fee = 1500.0
            sub.expiry_date = datetime.utcnow() + timedelta(days=30)
        else:
            sub = Subscription(
                user_id=current_user.id,
                subscription_type="premium",
                monthly_fee=1500.0,
                start_date=datetime.utcnow(),
                expiry_date=datetime.utcnow() + timedelta(days=30),
            )
            db.session.add(sub)

        db.session.commit()

        NotificationService.create(
            user_id=current_user.id,
            title="Premium Activated!",
            message="Your account has been upgraded to Premium. "
                    "Enjoy advanced routing, priority features, and more!",
            notification_type="system",
        )
        flash("🎉 Your account has been upgraded to Premium!", "success")
        return redirect(url_for("main.dashboard"))

    return render_template("auth/upgrade.html",
                           stripe_key="pk_test_mock",
                           fee=1500.0)


@auth_bp.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    if request.method == "POST":
        current_user.first_name = request.form.get("first_name", current_user.first_name).strip()
        current_user.last_name = request.form.get("last_name", current_user.last_name).strip()
        current_user.phone = request.form.get("phone", current_user.phone).strip()
        current_user.emergency_contact_name = request.form.get("emergency_contact_name", "").strip()
        current_user.emergency_contact_phone = request.form.get("emergency_contact_phone", "").strip()
        db.session.commit()
        flash("Profile updated successfully.", "success")
        return redirect(url_for("auth.profile"))

    return render_template("auth/profile.html", user=current_user)


# --- API endpoint for JWT token ---
@auth_bp.route("/api/token", methods=["POST"])
def api_token():
    data = request.get_json()
    if not data:
        return jsonify({"error": "No data provided"}), 400
    user = User.query.filter_by(email=data.get("email")).first()
    if not user or not user.check_password(data.get("password", "")):
        return jsonify({"error": "Invalid credentials"}), 401
    token = create_access_token(identity=user)
    return jsonify({"access_token": token, "role": user.role}), 200
