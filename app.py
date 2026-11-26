import sqlite3
import csv
import io
from datetime import datetime, date

from flask import Flask, render_template, request, jsonify, Response

app = Flask(__name__)

DATABASE = "database.db"

STATUSES = [
    "Booking Confirmed",
    "Puja Started",
    "Puja Completed",
    "Video Available"
]

# Only these columns can be used for sorting.
SORT_COLUMNS = {
    "id": "id",
    "devotee": "devotee",
    "puja": "puja",
    "date": "booking_date",
    "amount": "amount",
    "status": "status"
}


def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


def create_notification(conn, booking_id, devotee, puja, status):
    """Create a notification using the devotee, Puja and booking ID."""
    templates = {
        "Booking Confirmed":
            "Hello {name}, your booking for {puja} has been confirmed. Booking ID: #{id}.",
        "Puja Started":
            "Hello {name}, your {puja} has started. Booking ID: #{id}.",
        "Puja Completed":
            "Hello {name}, your {puja} has been successfully completed. Booking ID: #{id}.",
        "Video Available":
            "Hello {name}, your {puja} video is now available. Booking ID: #{id}."
    }

    message = templates[status].format(
        name=devotee,
        puja=puja,
        id=booking_id
    )

    conn.execute(
        """
        INSERT INTO notifications (booking_id, message, created_at)
        VALUES (?, ?, ?)
        """,
        (
            booking_id,
            message,
            datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        )
    )


def initialize_database():
    conn = get_db()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS bookings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            devotee TEXT NOT NULL,
            puja TEXT NOT NULL,
            status TEXT NOT NULL,
            booking_date TEXT,
            amount REAL NOT NULL DEFAULT 0
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS notifications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            booking_id INTEGER,
            message TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    """)

    # Migrate databases created by the earlier version of this project.
    existing_columns = {
        row["name"]
        for row in conn.execute("PRAGMA table_info(bookings)").fetchall()
    }

    if "booking_date" not in existing_columns:
        conn.execute("ALTER TABLE bookings ADD COLUMN booking_date TEXT")

    if "amount" not in existing_columns:
        conn.execute(
            "ALTER TABLE bookings ADD COLUMN amount REAL NOT NULL DEFAULT 0"
        )

    # Fill dates for older bookings that existed before the migration.
    conn.execute("""
        UPDATE bookings
        SET booking_date = ?
        WHERE booking_date IS NULL OR booking_date = ''
    """, (date.today().isoformat(),))

    count = conn.execute(
        "SELECT COUNT(*) FROM bookings"
    ).fetchone()[0]

    if count == 0:
        sample_bookings = [
            ("Rahul Sharma", "Satyanarayan Puja", "Booking Confirmed",
             date.today().isoformat(), 1500),
            ("Priya Das", "Durga Puja", "Booking Confirmed",
             date.today().isoformat(), 2500),
            ("Amit Roy", "Rudrabhishek Puja", "Puja Started",
             date.today().isoformat(), 1800),
            ("Sneha Gupta", "Lakshmi Puja", "Puja Completed",
             date.today().isoformat(), 1200),
            ("Arjun Singh", "Ganesh Puja", "Booking Confirmed",
             date.today().isoformat(), 1000)
        ]

        conn.executemany("""
            INSERT INTO bookings
                (devotee, puja, status, booking_date, amount)
            VALUES (?, ?, ?, ?, ?)
        """, sample_bookings)

    conn.commit()
    conn.close()


@app.route("/")
def home():
    return render_template("index.html")


# GET BOOKINGS, WITH OPTIONAL SORTING
@app.route("/api/bookings", methods=["GET"])
def get_bookings():
    sort_by = request.args.get("sort_by", "id")
    order = request.args.get("order", "desc").lower()

    # Ignore unknown sort fields and invalid sort directions.
    sort_column = SORT_COLUMNS.get(sort_by, "id")
    sort_order = "ASC" if order == "asc" else "DESC"

    conn = get_db()
    rows = conn.execute(
        f"SELECT * FROM bookings ORDER BY {sort_column} {sort_order}, id DESC"
    ).fetchall()
    conn.close()

    return jsonify([dict(row) for row in rows])


# ADD NEW BOOKING
@app.route("/api/bookings", methods=["POST"])
def add_booking():
    data = request.get_json(silent=True) or {}

    devotee = str(data.get("devotee", "")).strip()
    puja = str(data.get("puja", "")).strip()
    booking_date = str(data.get("booking_date") or date.today().isoformat()).strip()

    try:
        amount = float(data.get("amount", 0))
        if amount < 0:
            raise ValueError
    except (TypeError, ValueError):
        return jsonify({"error": "Amount must be a valid non-negative number."}), 400

    if not devotee or not puja:
        return jsonify({
            "error": "Devotee name and Puja name are required."
        }), 400

    if len(devotee) > 100 or len(puja) > 100:
        return jsonify({
            "error": "Devotee and Puja names must not exceed 100 characters."
        }), 400

    try:
        datetime.strptime(booking_date, "%Y-%m-%d")
    except ValueError:
        return jsonify({"error": "Booking date must use YYYY-MM-DD format."}), 400

    conn = get_db()
    cursor = conn.execute("""
        INSERT INTO bookings
            (devotee, puja, status, booking_date, amount)
        VALUES (?, ?, ?, ?, ?)
    """, (devotee, puja, "Booking Confirmed", booking_date, amount))

    booking_id = cursor.lastrowid
    create_notification(
        conn, booking_id, devotee, puja, "Booking Confirmed"
    )

    booking = conn.execute(
        "SELECT * FROM bookings WHERE id = ?", (booking_id,)
    ).fetchone()

    conn.commit()
    conn.close()

    return jsonify({
        "success": True,
        "message": "Booking created successfully!",
        "booking": dict(booking)
    }), 201


# EDIT EXISTING BOOKING
@app.route("/api/bookings/<int:booking_id>", methods=["PUT"])
def edit_booking(booking_id):
    data = request.get_json(silent=True) or {}

    devotee = str(data.get("devotee", "")).strip()
    puja = str(data.get("puja", "")).strip()

    if not devotee or not puja:
        return jsonify({
            "error": "Devotee name and Puja name are required."
        }), 400

    if len(devotee) > 100 or len(puja) > 100:
        return jsonify({
            "error": "Devotee and Puja names must not exceed 100 characters."
        }), 400

    conn = get_db()
    booking = conn.execute(
        "SELECT * FROM bookings WHERE id = ?", (booking_id,)
    ).fetchone()

    if not booking:
        conn.close()
        return jsonify({"error": "Booking not found."}), 404

    booking_date = data.get("booking_date", booking["booking_date"])
    amount_value = data.get("amount", booking["amount"])

    try:
        datetime.strptime(str(booking_date), "%Y-%m-%d")
        amount = float(amount_value)
        if amount < 0:
            raise ValueError
    except (TypeError, ValueError):
        conn.close()
        return jsonify({
            "error": "Enter a valid date (YYYY-MM-DD) and non-negative amount."
        }), 400

    conn.execute("""
        UPDATE bookings
        SET devotee = ?, puja = ?, booking_date = ?, amount = ?
        WHERE id = ?
    """, (devotee, puja, booking_date, amount, booking_id))

    updated = conn.execute(
        "SELECT * FROM bookings WHERE id = ?", (booking_id,)
    ).fetchone()

    conn.commit()
    conn.close()

    return jsonify({
        "success": True,
        "message": "Booking updated successfully!",
        "booking": dict(updated)
    })


# DELETE BOOKING
@app.route("/api/bookings/<int:booking_id>", methods=["DELETE"])
def delete_booking(booking_id):
    conn = get_db()

    booking = conn.execute(
        "SELECT * FROM bookings WHERE id = ?", (booking_id,)
    ).fetchone()

    if not booking:
        conn.close()
        return jsonify({"error": "Booking not found."}), 404

    conn.execute(
        "DELETE FROM notifications WHERE booking_id = ?", (booking_id,)
    )
    conn.execute(
        "DELETE FROM bookings WHERE id = ?", (booking_id,)
    )

    conn.commit()
    conn.close()

    return jsonify({
        "success": True,
        "message": "Booking deleted successfully!"
    })


# UPDATE BOOKING STATUS AND CREATE A NOTIFICATION
@app.route("/api/bookings/<int:booking_id>/status", methods=["PUT"])
def update_status(booking_id):
    data = request.get_json(silent=True) or {}
    new_status = data.get("status")

    if new_status not in STATUSES:
        return jsonify({"error": "Invalid booking status."}), 400

    conn = get_db()
    booking = conn.execute(
        "SELECT * FROM bookings WHERE id = ?", (booking_id,)
    ).fetchone()

    if not booking:
        conn.close()
        return jsonify({"error": "Booking not found."}), 404

    current_index = STATUSES.index(booking["status"])
    new_index = STATUSES.index(new_status)

    if new_index != current_index + 1:
        conn.close()
        return jsonify({
            "error": "Booking must follow the defined workflow."
        }), 400

    conn.execute(
        "UPDATE bookings SET status = ? WHERE id = ?",
        (new_status, booking_id)
    )

    create_notification(
        conn,
        booking_id,
        booking["devotee"],
        booking["puja"],
        new_status
    )

    conn.commit()
    conn.close()

    return jsonify({
        "success": True,
        "message": "Booking status updated successfully!",
        "status": new_status
    })


# GET NOTIFICATION HISTORY
@app.route("/api/notifications", methods=["GET"])
def get_notifications():
    conn = get_db()
    rows = conn.execute("""
        SELECT * FROM notifications
        ORDER BY id DESC
    """).fetchall()
    conn.close()

    return jsonify([dict(row) for row in rows])


# EXPORT BOOKINGS TO CSV
@app.route("/api/bookings/export", methods=["GET"])
def export_bookings():
    conn = get_db()
    rows = conn.execute(
        "SELECT * FROM bookings ORDER BY id DESC"
    ).fetchall()
    conn.close()

    output = io.StringIO()
    writer = csv.writer(output)

    writer.writerow([
        "Booking ID",
        "Devotee Name",
        "Puja Name",
        "Booking Date",
        "Amount",
        "Status"
    ])

    for booking in rows:
        writer.writerow([
            booking["id"],
            booking["devotee"],
            booking["puja"],
            booking["booking_date"],
            booking["amount"],
            booking["status"]
        ])

    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={
            "Content-Disposition": "attachment; filename=bookings.csv"
        }
    )


if __name__ == "__main__":
    initialize_database()
    app.run(debug=True)
