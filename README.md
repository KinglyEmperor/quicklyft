# ⚡ QuickLyft — Transport & Delivery Management System

> A ride-hailing and delivery platform for Jamaica, built as a **Software Product Line (SPL)** system.  
> University of the West Indies | SWEN3920 | Group Project | **Pathfinders**

---

## 🧑‍💼 Team — Pathfinders

| Name | Role |
|---|---|
| Tristan Eunick | Project Manager |
| Aisha Forrester | Solution Architect |
| Amoye Walters | UI Developer |
| Josiah King | Senior Developer |

---

## 📖 Overview

QuickLyft is a full-stack web application that connects **customers**, **drivers**, and **administrators** through a unified digital transport platform. It supports ride-hailing, package delivery, real-time GPS tracking, advanced route planning, multi-payment processing, and premium subscription tiers — all modelled around the SPL architecture from the SWEN3920 capstone.

---

## 🛠 Tech Stack

| Layer | Technology |
|---|---|
| Backend | Python 3.11 + Flask 3.0 |
| Database | SQLite (dev) / MySQL (prod) via SQLAlchemy ORM |
| Auth | Flask-Login + Flask-JWT-Extended |
| Real-time | Flask-SocketIO (WebSockets) |
| Frontend | Jinja2 + Bootstrap 5 + Leaflet.js |
| Maps | OpenStreetMap tiles + OSRM routing |
| Payments | Stripe API (sandbox/mocked) |
| Routing Algorithms | BFS, Dijkstra, A* (custom Python implementation) |

---

## 🚀 Quick Start

### 1. Clone the repository
```bash
git clone https://github.com/pathfinders/quicklyft.git
cd quicklyft
```

### 2. Create a virtual environment
```bash
python -m venv venv
source venv/bin/activate        # macOS/Linux
venv\Scripts\activate           # Windows
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure environment
```bash
cp .env.example .env
# Edit .env with your values (SECRET_KEY, STRIPE keys, etc.)
```

### 5. Seed the database
```bash
python seed.py
```

### 6. Run the app
```bash
python run.py
```

Open your browser at **http://localhost:5000**

---

## 🔐 Default Login Credentials

| Role | Email | Password |
|---|---|---|
| Admin | admin@quicklyft.com | Admin@1234 |
| Customer (Standard) | tristan@example.com | Customer@1234 |
| Customer (Premium) | aisha@example.com | Customer@1234 |
| Customer (Standard) | amoye@example.com | Customer@1234 |
| Driver (Premium) | josiah@driver.com | Driver@1234 |
| Driver (Standard) | marcus@driver.com | Driver@1234 |
| Driver (Standard) | diana@driver.com | Driver@1234 |

---

## ✨ Features

### Account Management
- ✅ Register as Customer or Driver (Standard or Premium)
- ✅ Login / Logout with JWT session cookies
- ✅ Upgrade to Premium (mock Stripe payment)
- ✅ Profile management + emergency contacts
- ✅ Submit appeal for banned/suspended accounts
- ✅ Admin: Ban / Unban / Suspend / Unsuspend accounts

### Reservations
- ✅ Book on-demand or advance rides (UberX, UberXL, UberBlack, Comfort)
- ✅ Book deliveries with item details, recipient info, and instructions
- ✅ Driver accepts / starts / completes trips
- ✅ Auto-assign drivers (premium drivers prioritised — REQ-19)
- ✅ Cancel bookings with reason

### Payments
- ✅ Fare breakdown: base fare + dynamic service fee
- ✅ Dynamic pricing: peak hours × 1.5, bad weather × 1.3, high demand × 1.2
- ✅ Payment methods: Cash / Card (Stripe) / Loyalty Points
- ✅ Pay before (rides) or after (deliveries)
- ✅ Digital receipt generation
- ✅ Loyalty points earn & redeem

### Tracking & Navigation
- ✅ Live map tracking via SocketIO + Leaflet.js + OpenStreetMap
- ✅ GPS deviation detection (300m threshold)
- ✅ Auto-notify driver, customer, admin on deviation
- ✅ Find Terminal Near Me (geolocation radius search)
- ✅ Plan My Trip with route visualisation

### Routing Algorithms (`app/utils/routing.py`)
- ✅ **BFS** — multi-leg route detection
- ✅ **Dijkstra** — shortest path & lowest cost
- ✅ **A\*** — fastest route (heuristic-based)
- ✅ Premium users get all three options with comparison

### Safety & Communication
- ✅ Find Me emergency button (active trips only) — notifies admins
- ✅ In-app notification system (SocketIO + DB)
- ✅ Weather alert broadcast (admin only)
- ✅ Two-way rating system (1–5 stars + comment)

### Premium Features
- ✅ **Premium Customers**: multi-leg routing, lowest fare comparison, advanced analytics
- ✅ **Premium Drivers**: priority assignment, see passenger rating before accepting
- ✅ **Premium Bus/Taxi Drivers**: passenger load prediction by route

### Admin Dashboard
- ✅ System stats: bookings, trips, revenue, users, appeals
- ✅ User management with role/status filters
- ✅ Vehicle verification
- ✅ Appeal review (approve / reject)
- ✅ Weather alert broadcasting

---

## 📁 Project Structure

```
quicklyft/
├── app/
│   ├── __init__.py          # App factory (Flask, SQLAlchemy, SocketIO, JWT)
│   ├── models/              # SQLAlchemy ORM models
│   │   ├── user.py          # User (Customer, Driver, Admin)
│   │   ├── vehicle.py       # Vehicle
│   │   ├── route.py         # Route
│   │   ├── booking.py       # Booking + Delivery
│   │   └── other.py         # Payment, Rating, Notification, Appeal, Terminal, Subscription
│   ├── routes/              # Flask blueprints
│   │   ├── auth.py          # /auth — login, register, upgrade
│   │   ├── bookings.py      # /bookings
│   │   ├── delivery.py      # /delivery
│   │   ├── payments.py      # /payments
│   │   ├── tracking.py      # /tracking
│   │   ├── routing.py       # /routing — terminals, plan trip
│   │   ├── drivers.py       # /drivers
│   │   ├── admin.py         # /admin
│   │   ├── notifications.py # /notifications
│   │   ├── reviews.py       # /reviews
│   │   └── socket_events.py # SocketIO event handlers
│   ├── services/            # Business logic layer
│   │   ├── booking_service.py
│   │   ├── payment_service.py
│   │   ├── notification_service.py
│   │   └── admin_service.py
│   ├── templates/           # Jinja2 HTML templates
│   ├── static/              # CSS + JS
│   └── utils/
│       ├── routing.py       # BFS, Dijkstra, A*, haversine, deviation detection
│       └── decorators.py    # @customer_required, @driver_required, @admin_required
├── config.py                # Dev / Prod / Test config
├── run.py                   # Entry point
├── seed.py                  # Database seeder
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

---

## 🏗 Business Rules Enforced

| Rule | Location |
|---|---|
| Booking cannot complete without payment | `BookingService.complete_booking()` |
| OutOfService vehicles cannot be assigned | `BookingService._auto_assign_driver()` |
| Premium features require Premium subscription | `@premium_required` decorator |
| Find Me only during active trip | `Booking.activate_find_me()` |
| Delivery vehicles only for deliveries | `BookingService.create_delivery_booking()` |
| Advance bookings must have future date | `BookingService.create_ride_booking()` |
| Service fee ≥ 0 | `Payment.compute_total()` |
| Premium drivers get priority assignment | `BookingService._auto_assign_driver()` sort key |

---

## 🌐 API Endpoints

All web routes return HTML (Jinja2). JSON APIs are prefixed with `/api/`:

| Endpoint | Method | Description |
|---|---|---|
| `/auth/api/token` | POST | Get JWT access token |
| `/bookings/api/list` | GET | List user's bookings |
| `/routing/api/terminals/nearby` | GET | Find nearby terminals |
| `/routing/api/plan` | POST | Calculate routes (BFS + Dijkstra + A*) |
| `/tracking/api/vehicle/<id>/location` | GET | Vehicle GPS position |
| `/tracking/api/vehicle/<id>/update` | POST | Driver location update |
| `/notifications/api/list` | GET | User notifications |
| `/notifications/api/unread-count` | GET | Unread count |
| `/payments/api/fare/<id>` | GET | Fare breakdown |
| `/reviews/api/user/<id>` | GET | User's ratings |

---

## 📄 References

- Gomaa, H. (2011). *Software Modeling and Design*. Cambridge University Press.
- Wiegers, K. (1999). *IEEE Software Requirements Specification Template*.
- Flask Documentation: https://flask.palletsprojects.com/
- SQLAlchemy Documentation: https://docs.sqlalchemy.org/

---

*QuickLyft — Moving Jamaica Forward* ⚡
