"""
Booking Service — enforces all business rules and invariants from the QuickLyft SRS.
"""
from datetime import datetime
import json

from app import db
from app.models.booking import Booking, Delivery
from app.models.vehicle import Vehicle
from app.models.user import User
from app.models.route import Route
from app.models.other import Payment, Notification
from app.services.payment_service import PaymentService
from app.services.notification_service import NotificationService
from app.utils.routing import haversine_km, estimate_fare_jmd, estimate_duration_min


class BookingService:

    # Base fare per ride type (JMD)
    RIDE_BASE_FARES = {
        "uberx": 400,
        "uberxl": 600,
        "uberblack": 900,
        "comfort": 700,
        "taxi": 350,
        "bus": 250,
        "mini_bus": 200,
        "jutc": 150,
    }
    PER_KM_RATE = 120  # JMD per km

    @staticmethod
    def create_ride_booking(customer: User, pickup_address: str, pickup_lat: float,
                            pickup_lng: float, dropoff_address: str, dropoff_lat: float,
                            dropoff_lng: float, ride_type: str = "uberx",
                            is_advance: bool = False, scheduled_at: datetime = None,
                            payment_timing: str = "before") -> Booking:
        """
        Create a ride booking and calculate route.
        Invariant: advance bookings must have a future scheduled_at.
        """
        # Invariant: advance booking must be in the future
        if is_advance:
            if not scheduled_at:
                raise ValueError("Scheduled time is required for advance bookings.")
            if scheduled_at <= datetime.utcnow():
                raise ValueError("Scheduled time must be in the future.")

        # Invariant: customer must be active
        if not customer.is_active_account:
            raise PermissionError("Account is suspended or banned.")

        # Calculate route
        dist_km = haversine_km(pickup_lat, pickup_lng, dropoff_lat, dropoff_lng)
        duration = estimate_duration_min(dist_km)
        base = BookingService.RIDE_BASE_FARES.get(ride_type, 400)
        fare = estimate_fare_jmd(dist_km, base=base, per_km=BookingService.PER_KM_RATE)

        route = Route(
            origin_address=pickup_address,
            origin_lat=pickup_lat,
            origin_lng=pickup_lng,
            destination_address=dropoff_address,
            destination_lat=dropoff_lat,
            destination_lng=dropoff_lng,
            algorithm="dijkstra",
            distance_km=round(dist_km, 2),
            duration_minutes=round(duration, 2),
            estimated_fare=round(fare, 2),
            polyline=json.dumps([
                [pickup_lat, pickup_lng],
                [dropoff_lat, dropoff_lng],
            ]),
        )
        db.session.add(route)
        db.session.flush()

        booking = Booking(
            customer_id=customer.id,
            booking_type="ride",
            ride_type=ride_type,
            status="pending",
            is_advance=is_advance,
            scheduled_at=scheduled_at,
            pickup_address=pickup_address,
            pickup_lat=pickup_lat,
            pickup_lng=pickup_lng,
            dropoff_address=dropoff_address,
            dropoff_lat=dropoff_lat,
            dropoff_lng=dropoff_lng,
            route_id=route.id,
            payment_timing=payment_timing,
        )
        booking.reference = booking.generate_reference()
        db.session.add(booking)
        db.session.flush()

        # Assign a driver automatically if on-demand
        if not is_advance:
            BookingService._auto_assign_driver(booking, ride_type, customer)

        db.session.commit()

        # Notify customer
        NotificationService.create(
            user_id=customer.id,
            title="Booking Created",
            message=f"Your ride ({booking.reference}) has been created. "
                    f"Estimated fare: JMD {fare:,.2f}",
            notification_type="booking_update",
            booking_id=booking.id,
        )
        return booking

    @staticmethod
    def create_delivery_booking(customer: User, pickup_address: str, pickup_lat: float,
                                pickup_lng: float, dropoff_address: str, dropoff_lat: float,
                                dropoff_lng: float, item_description: str,
                                recipient_name: str, recipient_phone: str,
                                delivery_instructions: str = None,
                                item_weight_kg: float = None, item_fragile: bool = False,
                                item_quantity: int = 1, is_advance: bool = False,
                                scheduled_at: datetime = None) -> Booking:
        """
        Create a delivery booking.
        Invariant: delivery must use a delivery-capable vehicle.
        """
        if is_advance and (not scheduled_at or scheduled_at <= datetime.utcnow()):
            raise ValueError("Advance delivery must have a future scheduled time.")

        if not customer.is_active_account:
            raise PermissionError("Account is suspended or banned.")

        dist_km = haversine_km(pickup_lat, pickup_lng, dropoff_lat, dropoff_lng)
        duration = estimate_duration_min(dist_km)
        fare = estimate_fare_jmd(dist_km, base=350, per_km=100)

        route = Route(
            origin_address=pickup_address,
            origin_lat=pickup_lat,
            origin_lng=pickup_lng,
            destination_address=dropoff_address,
            destination_lat=dropoff_lat,
            destination_lng=dropoff_lng,
            algorithm="dijkstra",
            distance_km=round(dist_km, 2),
            duration_minutes=round(duration, 2),
            estimated_fare=round(fare, 2),
            polyline=json.dumps([[pickup_lat, pickup_lng], [dropoff_lat, dropoff_lng]]),
        )
        db.session.add(route)
        db.session.flush()

        booking = Booking(
            customer_id=customer.id,
            booking_type="delivery",
            status="pending",
            is_advance=is_advance,
            scheduled_at=scheduled_at,
            pickup_address=pickup_address,
            pickup_lat=pickup_lat,
            pickup_lng=pickup_lng,
            dropoff_address=dropoff_address,
            dropoff_lat=dropoff_lat,
            dropoff_lng=dropoff_lng,
            route_id=route.id,
            payment_timing="after",
        )
        booking.reference = booking.generate_reference()
        db.session.add(booking)
        db.session.flush()

        delivery = Delivery(
            booking_id=booking.id,
            item_description=item_description,
            item_weight_kg=item_weight_kg,
            item_fragile=item_fragile,
            item_quantity=item_quantity,
            recipient_name=recipient_name,
            recipient_phone=recipient_phone,
            delivery_instructions=delivery_instructions,
        )
        db.session.add(delivery)

        # Auto-assign a delivery vehicle
        if not is_advance:
            BookingService._auto_assign_driver(booking, "delivery", customer)

        db.session.commit()

        NotificationService.create(
            user_id=customer.id,
            title="Delivery Created",
            message=f"Your delivery ({booking.reference}) has been created. "
                    f"Estimated cost: JMD {fare:,.2f}",
            notification_type="delivery_update",
            booking_id=booking.id,
        )
        return booking

    @staticmethod
    def _auto_assign_driver(booking: Booking, booking_subtype: str, customer: User):
        """
        Find the nearest available, eligible driver and assign them.
        Premium drivers get priority per SRS REQ-19.
        Invariant: OutOfService vehicles cannot be assigned.
        Invariant: Delivery vehicles only for deliveries.
        """
        from app.models.vehicle import Vehicle

        if booking.booking_type == "delivery":
            eligible_vehicles = Vehicle.query.filter_by(
                status="available", vehicle_type="delivery", is_verified=True
            ).all()
        else:
            eligible_vehicles = Vehicle.query.filter(
                Vehicle.status == "available",
                Vehicle.vehicle_type != "delivery",
                Vehicle.is_verified == True,
            ).all()

        if not eligible_vehicles:
            return  # No driver found, stays pending

        # Sort: premium drivers first (REQ-19), then by proximity
        def sort_key(v: Vehicle):
            driver = v.driver
            premium_priority = 0 if (driver and driver.is_premium) else 1
            dist = 999.0
            if v.current_lat and v.current_lng:
                dist = haversine_km(
                    v.current_lat, v.current_lng,
                    booking.pickup_lat, booking.pickup_lng,
                )
            return (premium_priority, dist)

        eligible_vehicles.sort(key=sort_key)
        chosen = eligible_vehicles[0]

        booking.vehicle_id = chosen.id
        booking.driver_id = chosen.driver_id
        booking.status = "driver_assigned"
        chosen.set_status("reserved")

        # Notify driver
        if chosen.driver_id:
            NotificationService.create(
                user_id=chosen.driver_id,
                title="New Trip Assigned",
                message=f"You have been assigned booking {booking.reference}. "
                        f"Pickup: {booking.pickup_address}",
                notification_type="booking_update",
                booking_id=booking.id,
            )

    @staticmethod
    def start_ride(booking: Booking, driver: User) -> Booking:
        """Driver confirms pickup and activates tracking."""
        if booking.driver_id != driver.id:
            raise PermissionError("You are not assigned to this booking.")
        if booking.status != "driver_assigned":
            raise ValueError("Booking is not in a state that can be started.")
        if booking.booking_type == "ride" and booking.payment_timing == "before" and not booking.is_paid:
            raise ValueError("Payment must be completed before the ride can start.")

        booking.status = "active"
        booking.started_at = datetime.utcnow()
        if booking.vehicle:
            booking.vehicle.set_status("enroute")
        db.session.commit()

        NotificationService.create(
            user_id=booking.customer_id,
            title="Your Ride Has Started",
            message=f"Booking {booking.reference} is now active. Your driver is on the way!",
            notification_type="tracking_update",
            booking_id=booking.id,
        )
        return booking

    @staticmethod
    def complete_booking(booking: Booking, driver: User) -> Booking:
        """
        Mark booking as completed.
        Invariant: cannot complete without payment.
        """
        if booking.driver_id != driver.id:
            raise PermissionError("You are not assigned to this booking.")
        if booking.status != "active":
            raise ValueError("Only active bookings can be completed.")
        if not booking.can_complete():
            raise ValueError("Payment must be processed before completing the booking.")

        booking.status = "completed"
        booking.completed_at = datetime.utcnow()
        if booking.vehicle:
            booking.vehicle.set_status("available")
        db.session.commit()

        NotificationService.create(
            user_id=booking.customer_id,
            title="Trip Completed",
            message=f"Booking {booking.reference} has been completed. Thank you for using QuickLyft!",
            notification_type="booking_update",
            booking_id=booking.id,
        )
        return booking

    @staticmethod
    def cancel_booking(booking: Booking, user: User, reason: str = None) -> Booking:
        if booking.status in ("completed", "cancelled"):
            raise ValueError("Cannot cancel a completed or already cancelled booking.")
        booking.status = "cancelled"
        booking.cancelled_at = datetime.utcnow()
        booking.cancellation_reason = reason
        if booking.vehicle:
            booking.vehicle.set_status("available")
        db.session.commit()
        return booking

    @staticmethod
    def activate_find_me(booking: Booking, customer: User):
        """
        Invariant: Find Me only available during an active trip.
        Shares location with emergency contacts.
        """
        if booking.customer_id != customer.id:
            raise PermissionError("Not authorised.")
        booking.activate_find_me()
        db.session.commit()

        # Notify admin and emergency contact
        from app.models.user import User as UserModel
        admins = UserModel.query.filter_by(role="admin").all()
        for admin in admins:
            NotificationService.create(
                user_id=admin.id,
                title="🚨 EMERGENCY — Find Me Activated",
                message=f"Customer {customer.full_name} activated Find Me on booking "
                        f"{booking.reference}. Location: {booking.pickup_lat}, {booking.pickup_lng}",
                notification_type="emergency",
                booking_id=booking.id,
            )
        return booking
