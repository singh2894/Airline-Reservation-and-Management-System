from flask import Flask, render_template, request, jsonify
from transactions import (t1_new_booking, t2_new_aircraft_flight,
                           t3_group_booking, t4_seat_upgrade,
                           t5_flight_delay, t6_maintenance,
                           t7_cancel_booking, t8_retire_aircraft)
from db import run_query

app = Flask(__name__)

# ── Main page ──────────────────────────────────────────────────────
@app.route("/")
def index():
    return render_template("index.html")

# ── T1 ─────────────────────────────────────────────────────────────
@app.route("/api/t1", methods=["POST"])
def api_t1():
    d = request.json
    result = t1_new_booking(
        d["passenger_id"], d["passport_no"], d["first_name"], d["last_name"],
        d["contact_no"], d["email"], d["dob"],
        d["booking_id"], d["seat_no"], d["flight_id"],
        d["payment_id"], d["amount"]
    )
    return jsonify(result)

# ── T2 ─────────────────────────────────────────────────────────────
@app.route("/api/t2", methods=["POST"])
def api_t2():
    d = request.json
    result = t2_new_aircraft_flight(
        d["tail_no"], d["model"], d["manufacturer"],
        d["max_range"], d["fuel_capacity"], d["total_seats"], d["airline_id"],
        d["flight_id"], d["destination"], d["departure_time"],
        d["arrival_time"], d["dep_airport"], d["arr_airport"]
    )
    return jsonify(result)

# ── T3 ─────────────────────────────────────────────────────────────
@app.route("/api/t3", methods=["POST"])
def api_t3():
    d = request.json
    result = t3_group_booking(
        d["p1_id"], d["p1_passport"], d["p1_first"], d["p1_last"], d["p1_email"], d["p1_dob"],
        d["p2_id"], d["p2_passport"], d["p2_first"], d["p2_last"], d["p2_email"], d["p2_dob"],
        d["flight_id"],
        d["b1_id"], d["seat1"], d["pay1_id"], d["amount1"],
        d["b2_id"], d["seat2"], d["pay2_id"], d["amount2"]
    )
    return jsonify(result)

# ── T4 ─────────────────────────────────────────────────────────────
@app.route("/api/t4", methods=["POST"])
def api_t4():
    d = request.json
    result = t4_seat_upgrade(d["booking_id"], d["passenger_id"],
                              d["new_seat"], d["new_amount"])
    return jsonify(result)

# ── T5 ─────────────────────────────────────────────────────────────
@app.route("/api/t5", methods=["POST"])
def api_t5():
    d = request.json
    result = t5_flight_delay(d["flight_id"], d["new_departure"], d["new_arrival"])
    return jsonify(result)

# ── T6 ─────────────────────────────────────────────────────────────
@app.route("/api/t6", methods=["POST"])
def api_t6():
    d = request.json
    result = t6_maintenance(d["log_id"], d["tail_no"], d["health_status"])
    return jsonify(result)

# ── T7 ─────────────────────────────────────────────────────────────
@app.route("/api/t7", methods=["POST"])
def api_t7():
    d = request.json
    result = t7_cancel_booking(d["cancellation_id"], d["booking_id"],
                                d["payment_id"], d["refund_amount"],
                                d["passenger_id"])
    return jsonify(result)

# ── T8 ─────────────────────────────────────────────────────────────
@app.route("/api/t8", methods=["POST"])
def api_t8():
    d = request.json
    result = t8_retire_aircraft(d["tail_no"])
    return jsonify(result)

# ── Live data helpers ───────────────────────────────────────────────
@app.route("/api/flights")
def api_flights():
    rows = run_query("SELECT flight_id, destination, flight_status, departure_time FROM FLIGHT ORDER BY flight_id DESC LIMIT 20", fetch=True)
    return jsonify(rows)

@app.route("/api/bookings")
def api_bookings():
    rows = run_query("SELECT booking_id, seat_no, passenger_id, flight_id FROM BOOKING ORDER BY booking_id DESC LIMIT 20", fetch=True)
    return jsonify(rows)

@app.route("/api/revenue")
def api_revenue():
    rows = run_query("SELECT name, total_revenue FROM vw_airline_revenue", fetch=True)
    return jsonify(rows)

if __name__ == "__main__":
    app.run(debug=True, port=5000)
