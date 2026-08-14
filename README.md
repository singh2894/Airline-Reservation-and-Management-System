# Airline Reservation and Management System

A global airline management system covering bookings, seat allocation, payments, maintenance, and crew management. Components are interconnected, with real-time data and strict transaction control ensuring consistency and preventing overbooking.

Built with **Flask** (Python) and **MySQL**, with a single-page web UI for running each transaction and viewing live data.

## Features

Eight ACID transactions, each running as an all-or-nothing unit (commit on success, rollback on any error):

| # | Transaction | Description |
|---|-------------|-------------|
| T1 | New Booking | Register a passenger, book a seat, and record payment |
| T2 | New Aircraft & Flight | Add an aircraft and schedule its flight |
| T3 | Group Booking | Book two passengers on the same flight together |
| T4 | Seat Upgrade | Move a booking to a new seat and adjust payment |
| T5 | Flight Delay | Update departure/arrival times for a flight |
| T6 | Maintenance | Log a maintenance record and update aircraft health |
| T7 | Cancel Booking | Cancel a booking and process the refund |
| T8 | Retire Aircraft | Retire an aircraft from the fleet |

Database triggers enforce integrity (seat must exist, no duplicate seat booking, payment amount validation), and views power live dashboards for recent flights, bookings, and airline revenue.

## Project Structure

```
├── app.py            # Flask app — routes for the UI and /api/t1 … /api/t8
├── transactions.py   # The 8 transaction functions (commit/rollback logic)
├── db.py             # MySQL connection config and query helper
└── templates/
    └── index.html    # Web UI
```

## Setup

1. **Install dependencies**

   ```bash
   pip install -r requirements.txt
   ```

2. **Set up the database**

   Create a MySQL database named `Airline` with the required tables (`PASSENGER`, `BOOKING`, `PAYMENT`, `FLIGHT`, `AIRCRAFT`, …), triggers, and views (`vw_passenger_booking_summary`, `vw_airline_revenue`).

3. **Configure credentials**

   `db.py` reads the connection settings from environment variables:

   ```bash
   set DB_HOST=localhost
   set DB_USER=root
   set DB_PASSWORD=yourpassword
   set DB_NAME=Airline
   ```

4. **Run the app**

   ```bash
   python app.py
   ```

   Open http://127.0.0.1:5000/ in your browser.

## API Endpoints

- `POST /api/t1` … `/api/t8` — run the corresponding transaction (JSON body)
- `GET /api/flights` — 20 most recent flights
- `GET /api/bookings` — 20 most recent bookings
- `GET /api/revenue` — revenue per airline
