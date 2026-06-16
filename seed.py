"""
seed.py — Populates the QuickLyft database with realistic sample data.
Run: python seed.py
"""
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

from datetime import datetime, timedelta
from app import create_app, db
from app.models.user import User
from app.models.vehicle import Vehicle
from app.models.booking import Booking, Delivery
from app.models.route import Route
from app.models.other import Payment, Terminal, Subscription, Rating, Notification
import json
import random
import string


def generate_ref():
    return "QL" + "".join(random.choices(string.ascii_uppercase + string.digits, k=8))


def seed():
    app = create_app("development")
    with app.app_context():
        print("🌱 Seeding QuickLyft database…")
        db.drop_all()
        db.create_all()

        # ── Terminals ──────────────────────────────────────────────────────────
        terminals_data = [
            {"name": "Half Way Tree Transport Centre", "address": "Half Way Tree, Kingston", "lat": 17.9714, "lng": -76.7936, "type": "jutc_terminal", "parish": "Kingston"},
            {"name": "New Kingston Bus Park", "address": "Knutsford Blvd, New Kingston", "lat": 18.0179, "lng": -76.7948, "type": "taxi_rank", "parish": "Kingston"},
            {"name": "Portmore Transport Hub", "address": "Portmore Mall, St. Catherine", "lat": 17.9446, "lng": -76.8833, "type": "bus_stop", "parish": "St. Catherine"},
            {"name": "Spanish Town Terminal", "address": "White Marl, St. Catherine", "lat": 17.9910, "lng": -76.9570, "type": "jutc_terminal", "parish": "St. Catherine"},
            {"name": "Papine Square", "address": "Papine, Kingston", "lat": 18.0107, "lng": -76.7411, "type": "taxi_rank", "parish": "Kingston"},
            {"name": "Constant Spring Bus Stop", "address": "Constant Spring Rd, Kingston", "lat": 18.0421, "lng": -76.7986, "type": "bus_stop", "parish": "Kingston"},
        ]
        terminals = []
        for td in terminals_data:
            t = Terminal(
                name=td["name"], address=td["address"],
                lat=td["lat"], lng=td["lng"],
                terminal_type=td["type"], parish=td["parish"],
            )
            db.session.add(t)
            terminals.append(t)
        db.session.flush()
        print(f"  ✅ {len(terminals)} terminals created")

        # ── Admin ──────────────────────────────────────────────────────────────
        admin = User(
            first_name="Admin", last_name="QuickLyft",
            email="admin@quicklyft.com", role="admin",
            account_type="standard", status="active",
        )
        admin.set_password("Admin@1234")
        db.session.add(admin)

        # ── Customers ─────────────────────────────────────────────────────────
        customers_data = [
            ("Tristan", "Eunick",    "tristan@example.com",  "+1-876-500-1001", "standard"),
            ("Aisha",   "Forrester", "aisha@example.com",    "+1-876-500-1002", "premium"),
            ("Amoye",   "Walters",   "amoye@example.com",    "+1-876-500-1003", "standard"),
        ]
        customers = []
        for fn, ln, email, phone, acc_type in customers_data:
            u = User(
                first_name=fn, last_name=ln,
                email=email, phone=phone,
                role="customer", account_type=acc_type,
                loyalty_points=random.randint(50, 300),
                average_rating=round(random.uniform(4.0, 5.0), 1),
                emergency_contact_name="Emergency Contact",
                emergency_contact_phone="+1-876-999-0000",
            )
            u.set_password("Customer@1234")
            db.session.add(u)
            customers.append(u)
        db.session.flush()

        # Subscriptions for customers
        for c in customers:
            sub = Subscription(
                user_id=c.id,
                subscription_type=c.account_type,
                monthly_fee=1500.0 if c.is_premium else 0.0,
                start_date=datetime.utcnow() - timedelta(days=15),
                expiry_date=datetime.utcnow() + timedelta(days=15) if c.is_premium else None,
            )
            db.session.add(sub)
        print(f"  ✅ {len(customers)} customers created (1 premium)")

        # ── Drivers ───────────────────────────────────────────────────────────
        drivers_data = [
            ("Josiah", "King",    "josiah@driver.com",   "+1-876-600-2001", "premium"),
            ("Marcus", "Brown",   "marcus@driver.com",   "+1-876-600-2002", "standard"),
            ("Diana",  "Clarke",  "diana@driver.com",    "+1-876-600-2003", "standard"),
        ]
        drivers = []
        for fn, ln, email, phone, acc_type in drivers_data:
            d = User(
                first_name=fn, last_name=ln,
                email=email, phone=phone,
                role="driver", account_type=acc_type,
                average_rating=round(random.uniform(4.2, 4.9), 1),
            )
            d.set_password("Driver@1234")
            db.session.add(d)
            drivers.append(d)
        db.session.flush()

        # Subscriptions for drivers
        for d in drivers:
            sub = Subscription(
                user_id=d.id,
                subscription_type=d.account_type,
                monthly_fee=1500.0 if d.is_premium else 0.0,
                start_date=datetime.utcnow() - timedelta(days=10),
                expiry_date=datetime.utcnow() + timedelta(days=20) if d.is_premium else None,
            )
            db.session.add(sub)
        print(f"  ✅ {len(drivers)} drivers created (1 premium)")

        # ── Vehicles ──────────────────────────────────────────────────────────
        vehicles_data = [
            (drivers[0].id, "PB 1234", "Toyota", "Corolla", 2022, "Silver", 4, "ride_hailing", 17.9720, -76.7940),
            (drivers[1].id, "JA 5678", "Honda",  "Fit",     2019, "Red",    4, "taxi",          17.9700, -76.7920),
            (drivers[2].id, "ST 9012", "Isuzu",  "NLR",     2020, "White",  2, "delivery",      17.9800, -76.7900),
        ]
        vehicles = []
        for vid, plate, make, model, year, color, cap, vtype, lat, lng in vehicles_data:
            v = Vehicle(
                driver_id=vid, license_plate=plate,
                make=make, model=model, year=year, color=color,
                capacity=cap, vehicle_type=vtype,
                status="available", is_verified=True,
                current_lat=lat, current_lng=lng,
            )
            db.session.add(v)
            vehicles.append(v)
        db.session.flush()
        print(f"  ✅ {len(vehicles)} vehicles created")

        # ── Sample Completed Booking ────────────────────────────────────────
        route1 = Route(
            origin_address="Half Way Tree, Kingston",
            origin_lat=17.9714, origin_lng=-76.7936,
            destination_address="New Kingston, Kingston",
            destination_lat=18.0179, destination_lng=-76.7948,
            algorithm="dijkstra",
            distance_km=4.2,
            duration_minutes=18.0,
            estimated_fare=904.0,
            polyline=json.dumps([[17.9714, -76.7936], [17.9900, -76.7942], [18.0179, -76.7948]]),
        )
        db.session.add(route1)
        db.session.flush()

        booking1 = Booking(
            reference=generate_ref(),
            customer_id=customers[0].id,
            driver_id=drivers[0].id,
            vehicle_id=vehicles[0].id,
            route_id=route1.id,
            booking_type="ride",
            ride_type="uberx",
            status="completed",
            pickup_address="Half Way Tree, Kingston",
            pickup_lat=17.9714, pickup_lng=-76.7936,
            dropoff_address="New Kingston, Kingston",
            dropoff_lat=18.0179, dropoff_lng=-76.7948,
            is_paid=True,
            payment_timing="before",
            created_at=datetime.utcnow() - timedelta(hours=3),
            started_at=datetime.utcnow() - timedelta(hours=2, minutes=50),
            completed_at=datetime.utcnow() - timedelta(hours=2, minutes=30),
        )
        db.session.add(booking1)
        db.session.flush()

        payment1 = Payment(
            booking_id=booking1.id,
            method="card",
            base_fare=904.0,
            distance_fare=0.0,
            service_fee=72.32,
            discount=0.0,
            total_amount=976.32,
            status="completed",
            loyalty_points_earned=48,
            completed_at=datetime.utcnow() - timedelta(hours=2, minutes=55),
        )
        db.session.add(payment1)

        # Rating for completed booking
        rating1 = Rating(
            booking_id=booking1.id,
            from_user_id=customers[0].id,
            to_user_id=drivers[0].id,
            stars=5,
            comment="Excellent ride, very punctual and professional!",
        )
        db.session.add(rating1)

        # ── Sample Delivery Booking ─────────────────────────────────────────
        route2 = Route(
            origin_address="Portmore, St. Catherine",
            origin_lat=17.9446, origin_lng=-76.8833,
            destination_address="Spanish Town, St. Catherine",
            destination_lat=17.9910, destination_lng=-76.9570,
            algorithm="dijkstra",
            distance_km=8.7,
            duration_minutes=28.0,
            estimated_fare=1220.0,
            polyline=json.dumps([[17.9446, -76.8833], [17.9700, -76.9200], [17.9910, -76.9570]]),
        )
        db.session.add(route2)
        db.session.flush()

        booking2 = Booking(
            reference=generate_ref(),
            customer_id=customers[1].id,
            driver_id=drivers[2].id,
            vehicle_id=vehicles[2].id,
            route_id=route2.id,
            booking_type="delivery",
            status="active",
            pickup_address="Portmore, St. Catherine",
            pickup_lat=17.9446, pickup_lng=-76.8833,
            dropoff_address="Spanish Town, St. Catherine",
            dropoff_lat=17.9910, dropoff_lng=-76.9570,
            is_paid=False,
            payment_timing="after",
            created_at=datetime.utcnow() - timedelta(minutes=40),
            started_at=datetime.utcnow() - timedelta(minutes=30),
        )
        db.session.add(booking2)
        db.session.flush()

        delivery1 = Delivery(
            booking_id=booking2.id,
            item_description="Documents and small electronics",
            item_weight_kg=1.5,
            item_fragile=True,
            item_quantity=3,
            recipient_name="Josie Thompson",
            recipient_phone="+1-876-777-0042",
            delivery_instructions="Call when you arrive. Leave at front gate if no answer.",
        )
        db.session.add(delivery1)

        # ── Pending Ride Booking ────────────────────────────────────────────
        route3 = Route(
            origin_address="Papine, Kingston",
            origin_lat=18.0107, origin_lng=-76.7411,
            destination_address="Constant Spring, Kingston",
            destination_lat=18.0421, destination_lng=-76.7986,
            algorithm="astar",
            distance_km=5.9,
            duration_minutes=22.0,
            estimated_fare=1108.0,
            polyline=json.dumps([[18.0107, -76.7411], [18.0300, -76.7700], [18.0421, -76.7986]]),
        )
        db.session.add(route3)
        db.session.flush()

        booking3 = Booking(
            reference=generate_ref(),
            customer_id=customers[2].id,
            booking_type="ride",
            ride_type="comfort",
            status="pending",
            pickup_address="Papine, Kingston",
            pickup_lat=18.0107, pickup_lng=-76.7411,
            dropoff_address="Constant Spring, Kingston",
            dropoff_lat=18.0421, dropoff_lng=-76.7986,
            route_id=route3.id,
            is_paid=False,
            payment_timing="before",
        )
        db.session.add(booking3)

        # ── Notifications ───────────────────────────────────────────────────
        notifs = [
            Notification(user_id=customers[0].id, title="Welcome to QuickLyft!", message="Your account is ready. Book your first ride!", notification_type="system"),
            Notification(user_id=customers[1].id, title="Premium Active", message="Your Premium subscription is active. Enjoy advanced routing!", notification_type="system"),
            Notification(user_id=drivers[0].id, title="Trip Completed", message="Great job! Your trip has been rated 5 stars.", notification_type="booking_update"),
            Notification(user_id=admin.id, title="New Vehicle Pending", message="A driver has registered a new vehicle for verification.", notification_type="system"),
        ]
        for n in notifs:
            db.session.add(n)

        db.session.commit()

        print()
        print("✅ Seed complete! Login credentials:")
        print("─" * 50)
        print(f"  Admin:    admin@quicklyft.com     / Admin@1234")
        print(f"  Customer: tristan@example.com      / Customer@1234  (Standard)")
        print(f"  Customer: aisha@example.com         / Customer@1234  (Premium)")
        print(f"  Customer: amoye@example.com         / Customer@1234  (Standard)")
        print(f"  Driver:   josiah@driver.com         / Driver@1234    (Premium)")
        print(f"  Driver:   marcus@driver.com         / Driver@1234    (Standard)")
        print(f"  Driver:   diana@driver.com          / Driver@1234    (Standard)")
        print("─" * 50)
        print("  Run: python run.py")


if __name__ == "__main__":
    seed()
