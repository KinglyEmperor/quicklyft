"""
Payment Service — handles fare calculation, dynamic pricing, and payment processing.
"""
from datetime import datetime

from app import db
from app.models.other import Payment, Notification
from app.models.booking import Booking
from app.models.user import User


class PaymentService:

    BASE_SERVICE_FEE_PERCENT = 0.07
    PEAK_HOUR_MULTIPLIER = 1.5
    BAD_WEATHER_MULTIPLIER = 1.3
    HIGH_DEMAND_MULTIPLIER = 1.2
    LOYALTY_POINT_VALUE = 1.0  # 1 point = JMD 1.00
    LOYALTY_EARN_RATE = 0.05   # earn 5 points per JMD 100 spent

    @staticmethod
    def calculate_fare(booking: Booking, weather_condition: str = "good",
                       demand_level: str = "normal") -> dict:
        """
        Calculate the full fare breakdown including dynamic service fee.
        REQ-24: Dynamic service fee based on demand and environmental conditions.
        Invariant: service fee >= 0.
        """
        route = booking.route
        if not route:
            raise ValueError("Booking has no associated route.")

        base_fare = route.estimated_fare or 500.0
        dist_km = route.distance_km or 0.0
        distance_fare = round(dist_km * 120, 2)

        # Dynamic service fee
        fee_pct = PaymentService.BASE_SERVICE_FEE_PERCENT
        multiplier = 1.0

        # Peak hours: 7–9am and 4–7pm
        hour = datetime.utcnow().hour
        if 7 <= hour <= 9 or 16 <= hour <= 19:
            multiplier = max(multiplier, PaymentService.PEAK_HOUR_MULTIPLIER)

        if weather_condition in ("careful", "dangerous"):
            multiplier = max(multiplier, PaymentService.BAD_WEATHER_MULTIPLIER)

        if demand_level == "high":
            multiplier = max(multiplier, PaymentService.HIGH_DEMAND_MULTIPLIER)

        service_fee = round(base_fare * fee_pct * multiplier, 2)
        service_fee = max(0.0, service_fee)  # Invariant

        total = round(base_fare + service_fee, 2)

        return {
            "base_fare": base_fare,
            "distance_fare": 0.0,
            "service_fee": service_fee,
            "discount": 0.0,
            "total_amount": total,
            "currency": "JMD",
            "multiplier": multiplier,
            "weather_condition": weather_condition,
            "demand_level": demand_level,
        }

    @staticmethod
    def process_payment(booking: Booking, method: str, customer: User,
                        weather_condition: str = "good",
                        demand_level: str = "normal",
                        loyalty_points_to_use: int = 0,
                        stripe_token: str = None) -> Payment:
        """
        Process a payment for a booking.
        Creates a Payment record and marks booking as paid.
        """
        if booking.is_paid:
            raise ValueError("Booking is already paid.")

        # Invariant: don't process payment if booking is cancelled
        if booking.status == "cancelled":
            raise ValueError("Cannot pay for a cancelled booking.")

        fare_data = PaymentService.calculate_fare(booking, weather_condition, demand_level)

        discount = 0.0
        loyalty_used = 0

        # Apply loyalty points
        if method == "loyalty_points" or loyalty_points_to_use > 0:
            available_points = customer.loyalty_points
            points_to_use = min(loyalty_points_to_use, available_points)
            discount = round(points_to_use * PaymentService.LOYALTY_POINT_VALUE, 2)
            discount = min(discount, fare_data["total_amount"])
            loyalty_used = points_to_use
            customer.loyalty_points -= loyalty_used

        total = max(0.0, round(fare_data["total_amount"] - discount, 2))

        # Simulate Stripe for card payments
        stripe_intent_id = None
        if method == "card":
            stripe_intent_id = f"pi_mock_{booking.reference}_{int(datetime.utcnow().timestamp())}"

        payment = Payment(
            booking_id=booking.id,
            method=method,
            base_fare=fare_data["base_fare"],
            distance_fare=fare_data["distance_fare"],
            service_fee=fare_data["service_fee"],
            discount=discount,
            total_amount=total,
            currency="JMD",
            status="completed",
            stripe_payment_intent_id=stripe_intent_id,
            loyalty_points_used=loyalty_used,
            loyalty_points_earned=int(total / 100 * 5),
            completed_at=datetime.utcnow(),
        )
        payment.compute_total()
        db.session.add(payment)

        # Mark booking as paid
        booking.is_paid = True

        # Award loyalty points
        customer.loyalty_points += payment.loyalty_points_earned

        db.session.commit()

        # Notify customer
        from app.services.notification_service import NotificationService
        NotificationService.create(
            user_id=customer.id,
            title="Payment Confirmed",
            message=f"Payment of JMD {total:,.2f} for booking {booking.reference} was successful. "
                    f"You earned {payment.loyalty_points_earned} loyalty points.",
            notification_type="booking_update",
            booking_id=booking.id,
        )
        return payment

    @staticmethod
    def get_receipt(payment: Payment) -> dict:
        booking = payment.booking
        return {
            "receipt_number": f"RCP-{payment.id:06d}",
            "booking_reference": booking.reference,
            "customer": booking.customer.full_name if booking.customer else "N/A",
            "driver": booking.driver.full_name if booking.driver else "N/A",
            "route": {
                "from": booking.pickup_address,
                "to": booking.dropoff_address,
            },
            "payment_method": payment.method,
            "breakdown": {
                "base_fare": payment.base_fare,
                "distance_fare": payment.distance_fare,
                "service_fee": payment.service_fee,
                "discount": payment.discount,
                "total": payment.total_amount,
            },
            "currency": payment.currency,
            "loyalty_points_earned": payment.loyalty_points_earned,
            "status": payment.status,
            "paid_at": payment.completed_at.isoformat() if payment.completed_at else None,
        }
