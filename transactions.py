import mysql.connector
from db import get_connection

# ─────────────────────────────────────────────────────────────────
#  Each function opens ONE connection, runs steps in a transaction,
#  COMMITs on success or ROLLBACKs on any error, and returns a
#  dict:  { "success": bool, "message": str, "data": list|None }
# ─────────────────────────────────────────────────────────────────

def _ok(message, data=None):
    return {"success": True,  "message": message, "data": data or []}

def _err(message):
    return {"success": False, "message": message, "data": []}


# ══════════════════════════════════════════════════════════════════
#  T1 — New Passenger Registers, Books a Flight, and Pays
#  Triggers: trg_booking_seat_must_exist,
#            trg_prevent_duplicate_seat_booking,
#            trg_validate_payment_amount
# ══════════════════════════════════════════════════════════════════
def t1_new_booking(passenger_id, passport_no, first_name, last_name,
                   contact_no, email, dob,
                   booking_id, seat_no, flight_id,
                   payment_id, amount):
    conn = get_connection()
    cur  = conn.cursor(dictionary=True)
    try:
        conn.start_transaction()

        cur.execute("""
            INSERT INTO PASSENGER
              (passenger_id, passport_no, first_name, last_name,
               contact_no, email, date_of_birth, loyalty_id)
            VALUES (%s,%s,%s,%s,%s,%s,%s,NULL)
        """, (passenger_id, passport_no, first_name, last_name,
              contact_no, email, dob))

        cur.execute("""
            INSERT INTO BOOKING (booking_id, seat_no, passenger_id, flight_id)
            VALUES (%s,%s,%s,%s)
        """, (booking_id, seat_no, passenger_id, flight_id))

        cur.execute("""
            INSERT INTO PAYMENT (payment_id, amount, payment_date, payment_status, booking_id)
            VALUES (%s,%s,CURDATE(),'PAID',%s)
        """, (payment_id, amount, booking_id))

        cur.execute("""
            SELECT passenger_id, first_name, last_name, booking_id,
                   seat_no, flight_id, payment_status, amount_paid
            FROM   vw_passenger_booking_summary
            WHERE  passenger_id = %s
        """, (passenger_id,))
        rows = cur.fetchall()

        conn.commit()
        return _ok("✅ Booking created successfully!", rows)

    except mysql.connector.Error as e:
        conn.rollback()
        return _err(f"❌ Transaction rolled back: {e.msg}")
    finally:
        cur.close(); conn.close()


# ══════════════════════════════════════════════════════════════════
#  T2 — Register New Aircraft and Assign to a New Flight
#  Triggers: trg_validate_flight_times
# ══════════════════════════════════════════════════════════════════
def t2_new_aircraft_flight(tail_no, model, manufacturer, max_range,
                            fuel_capacity, total_seats, airline_id,
                            flight_id, destination, departure_time,
                            arrival_time, dep_airport, arr_airport):
    conn = get_connection()
    cur  = conn.cursor(dictionary=True)
    try:
        conn.start_transaction()

        cur.execute("""
            INSERT INTO AIRCRAFT
              (tail_no, model, manufacturer, max_range, fuel_capacity,
               total_seats, total_flight_hours, status, airline_id)
            VALUES (%s,%s,%s,%s,%s,%s,0,'ACTIVE',%s)
        """, (tail_no, model, manufacturer, max_range,
              fuel_capacity, total_seats, airline_id))

        cur.execute("""
            INSERT INTO FLIGHT
              (flight_id, destination, departure_time, arrival_time,
               flight_status, departure_airport, arrival_airport, tail_no)
            VALUES (%s,%s,%s,%s,'SCHEDULED',%s,%s,%s)
        """, (flight_id, destination, departure_time, arrival_time,
              dep_airport, arr_airport, tail_no))

        # seed a few seats
        for s in ['1A','1B','10A','20A','20B']:
            cls = 'First' if s.startswith('1') else ('Business' if s=='10A' else 'Economy')
            cur.execute("INSERT INTO SEAT (seat_no, class, flight_id) VALUES (%s,%s,%s)",
                        (s, cls, flight_id))

        cur.execute("""
            SELECT flight_id, departure_airport_name, departure_city,
                   arrival_airport_name, arrival_city,
                   departure_time, arrival_time, flight_status,
                   aircraft_model, airline_name
            FROM   vw_flight_details
            WHERE  flight_id = %s
        """, (flight_id,))
        rows = cur.fetchall()

        conn.commit()
        return _ok("✅ Aircraft and flight registered successfully!", rows)

    except mysql.connector.Error as e:
        conn.rollback()
        return _err(f"❌ Transaction rolled back: {e.msg}")
    finally:
        cur.close(); conn.close()


# ══════════════════════════════════════════════════════════════════
#  T3 — Group Booking: 2 Passengers on Same Flight
#  Triggers: trg_booking_seat_must_exist (×2),
#            trg_prevent_duplicate_seat_booking (×2),
#            trg_validate_payment_amount (×2)
# ══════════════════════════════════════════════════════════════════
def t3_group_booking(p1_id, p1_passport, p1_first, p1_last, p1_email, p1_dob,
                     p2_id, p2_passport, p2_first, p2_last, p2_email, p2_dob,
                     flight_id,
                     b1_id, seat1, pay1_id, amount1,
                     b2_id, seat2, pay2_id, amount2):
    conn = get_connection()
    cur  = conn.cursor(dictionary=True)
    try:
        conn.start_transaction()

        for pid, pport, pfirst, plast, pemail, pdob in [
            (p1_id, p1_passport, p1_first, p1_last, p1_email, p1_dob),
            (p2_id, p2_passport, p2_first, p2_last, p2_email, p2_dob),
        ]:
            cur.execute("""
                INSERT INTO PASSENGER
                  (passenger_id, passport_no, first_name, last_name,
                   contact_no, email, date_of_birth, loyalty_id)
                VALUES (%s,%s,%s,%s,NULL,%s,%s,NULL)
            """, (pid, pport, pfirst, plast, pemail, pdob))

        cur.execute("INSERT INTO BOOKING (booking_id,seat_no,passenger_id,flight_id) VALUES(%s,%s,%s,%s)",
                    (b1_id, seat1, p1_id, flight_id))
        cur.execute("INSERT INTO BOOKING (booking_id,seat_no,passenger_id,flight_id) VALUES(%s,%s,%s,%s)",
                    (b2_id, seat2, p2_id, flight_id))

        cur.execute("INSERT INTO PAYMENT (payment_id,amount,payment_date,payment_status,booking_id) VALUES(%s,%s,CURDATE(),'PAID',%s)",
                    (pay1_id, amount1, b1_id))
        cur.execute("INSERT INTO PAYMENT (payment_id,amount,payment_date,payment_status,booking_id) VALUES(%s,%s,CURDATE(),'PAID',%s)",
                    (pay2_id, amount2, b2_id))

        cur.execute("""
            SELECT passenger_id, first_name, last_name, booking_id,
                   seat_no, flight_id, payment_status, amount_paid
            FROM   vw_passenger_booking_summary
            WHERE  passenger_id IN (%s,%s)
        """, (p1_id, p2_id))
        rows = cur.fetchall()

        conn.commit()
        return _ok("✅ Group booking completed successfully!", rows)

    except mysql.connector.Error as e:
        conn.rollback()
        return _err(f"❌ Transaction rolled back: {e.msg}")
    finally:
        cur.close(); conn.close()


# ══════════════════════════════════════════════════════════════════
#  T4 — Seat Upgrade + Payment Adjustment
#  Triggers: trg_validate_payment_amount_update
# ══════════════════════════════════════════════════════════════════
def t4_seat_upgrade(booking_id, passenger_id, new_seat, new_amount):
    conn = get_connection()
    cur  = conn.cursor(dictionary=True)
    try:
        conn.start_transaction()

        cur.execute("UPDATE BOOKING SET seat_no=%s WHERE booking_id=%s AND passenger_id=%s",
                    (new_seat, booking_id, passenger_id))

        cur.execute("UPDATE PAYMENT SET amount=%s, payment_status='PAID' WHERE booking_id=%s",
                    (new_amount, booking_id))

        cur.execute("""
            SELECT passenger_id, first_name, last_name,
                   booking_id, seat_no, amount_paid, payment_status
            FROM   vw_passenger_booking_summary
            WHERE  passenger_id = %s
        """, (passenger_id,))
        rows = cur.fetchall()

        conn.commit()
        return _ok("✅ Seat upgraded successfully!", rows)

    except mysql.connector.Error as e:
        conn.rollback()
        return _err(f"❌ Transaction rolled back: {e.msg}")
    finally:
        cur.close(); conn.close()


# ══════════════════════════════════════════════════════════════════
#  T5 — Flight Delay: Update Times + Status
#  Triggers: trg_validate_flight_times_update
# ══════════════════════════════════════════════════════════════════
def t5_flight_delay(flight_id, new_departure, new_arrival):
    conn = get_connection()
    cur  = conn.cursor(dictionary=True)
    try:
        conn.start_transaction()

        cur.execute("""
            UPDATE FLIGHT
            SET departure_time=%s, arrival_time=%s, flight_status='DELAYED'
            WHERE flight_id=%s
        """, (new_departure, new_arrival, flight_id))

        cur.execute("""
            SELECT flight_id, departure_time, arrival_time,
                   flight_status, departure_airport_name, arrival_airport_name
            FROM   vw_flight_details
            WHERE  flight_id = %s
        """, (flight_id,))
        rows = cur.fetchall()

        conn.commit()
        return _ok("✅ Flight marked as DELAYED!", rows)

    except mysql.connector.Error as e:
        conn.rollback()
        return _err(f"❌ Transaction rolled back: {e.msg}")
    finally:
        cur.close(); conn.close()


# ══════════════════════════════════════════════════════════════════
#  T6 — Aircraft Maintenance Log + Status Update
# ══════════════════════════════════════════════════════════════════
def t6_maintenance(log_id, tail_no, health_status):
    conn = get_connection()
    cur  = conn.cursor(dictionary=True)
    try:
        conn.start_transaction()

        cur.execute("""
            INSERT INTO MAINTENANCE_LOG (log_id, tail_no, health_status, inspection_date)
            VALUES (%s,%s,%s,CURDATE())
        """, (log_id, tail_no, health_status))

        cur.execute("UPDATE AIRCRAFT SET status='ACTIVE' WHERE tail_no=%s", (tail_no,))

        cur.execute("""
            SELECT tail_no, model, aircraft_status, total_flight_hours,
                   health_status, Inspection_date
            FROM   vw_aircraft_maintenance
            WHERE  tail_no = %s
        """, (tail_no,))
        rows = cur.fetchall()

        conn.commit()
        return _ok("✅ Maintenance log recorded!", rows)

    except mysql.connector.Error as e:
        conn.rollback()
        return _err(f"❌ Transaction rolled back: {e.msg}")
    finally:
        cur.close(); conn.close()


# ══════════════════════════════════════════════════════════════════
#  T7 — Cancel Booking + Refund
#  Triggers: trg_validate_refund_amount
# ══════════════════════════════════════════════════════════════════
def t7_cancel_booking(cancellation_id, booking_id, payment_id,
                      refund_amount, passenger_id):
    conn = get_connection()
    cur  = conn.cursor(dictionary=True)
    try:
        conn.start_transaction()

        cur.execute("""
            INSERT INTO CANCELLATION
              (cancellation_id, cancellation_date, refund_amount,
               payment_status, booking_id, payment_id)
            VALUES (%s,CURDATE(),%s,'REFUND PENDING',%s,%s)
        """, (cancellation_id, refund_amount, booking_id, payment_id))

        cur.execute("UPDATE PAYMENT SET payment_status='REFUNDED' WHERE booking_id=%s",
                    (booking_id,))

        cur.execute("""
            SELECT cancellation_id, cancellation_date, refund_amount,
                   refund_status, first_name, last_name,
                   booking_id, original_payment
            FROM   vw_cancellation_report
            WHERE  booking_id = %s
        """, (booking_id,))
        rows = cur.fetchall()

        cur.execute("DELETE FROM BOOKING WHERE booking_id=%s AND passenger_id=%s",
                    (booking_id, passenger_id))

        conn.commit()
        return _ok("✅ Booking cancelled and refund processed!", rows)

    except mysql.connector.Error as e:
        conn.rollback()
        return _err(f"❌ Transaction rolled back: {e.msg}")
    finally:
        cur.close(); conn.close()


# ══════════════════════════════════════════════════════════════════
#  T8 — Retire Aircraft (full cleanup)
# ══════════════════════════════════════════════════════════════════
def t8_retire_aircraft(tail_no):
    conn = get_connection()
    cur  = conn.cursor(dictionary=True)
    try:
        conn.start_transaction()

        cur.execute("UPDATE AIRCRAFT SET status='RETIRED' WHERE tail_no=%s", (tail_no,))
        cur.execute("DELETE FROM MAINTENANCE_LOG WHERE tail_no=%s", (tail_no,))
        cur.execute("""
            DELETE FROM SEAT WHERE flight_id IN
              (SELECT flight_id FROM FLIGHT WHERE tail_no=%s)
        """, (tail_no,))
        cur.execute("DELETE FROM FLIGHT WHERE tail_no=%s", (tail_no,))
        cur.execute("DELETE FROM AIRCRAFT WHERE tail_no=%s", (tail_no,))

        conn.commit()
        return _ok(f"✅ Aircraft {tail_no} retired and all records removed!", [])

    except mysql.connector.Error as e:
        conn.rollback()
        return _err(f"❌ Transaction rolled back: {e.msg}")
    finally:
        cur.close(); conn.close()
