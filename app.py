from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps

app = Flask(__name__)
app.secret_key = "change-this-secret-key"
DB = "bus_booking.db"

def get_db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    conn.executescript("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL
    );

    CREATE TABLE IF NOT EXISTS buses (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        bus_name TEXT NOT NULL,
        source TEXT NOT NULL,
        destination TEXT NOT NULL,
        travel_date TEXT NOT NULL,
        departure TEXT NOT NULL,
        seats INTEGER NOT NULL,
        fare REAL NOT NULL
    );

    CREATE TABLE IF NOT EXISTS bookings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        bus_id INTEGER NOT NULL,
        passenger_name TEXT NOT NULL,
        seats INTEGER NOT NULL,
        total_fare REAL NOT NULL,
        booking_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(user_id) REFERENCES users(id),
        FOREIGN KEY(bus_id) REFERENCES buses(id)
    );
    """)
    count = conn.execute("SELECT COUNT(*) FROM buses").fetchone()[0]
    if count == 0:
        buses = [
            ("Pondy Express", "Puducherry", "Chennai", "2026-08-20", "07:00 AM", 40, 250),
            ("Coastal Travels", "Chennai", "Puducherry", "2026-08-20", "10:30 AM", 35, 300),
            ("Green Line", "Puducherry", "Bangalore", "2026-08-21", "09:00 PM", 30, 650),
            ("City Rider", "Chennai", "Bangalore", "2026-08-21", "08:00 PM", 40, 800),
        ]
        conn.executemany("""
            INSERT INTO buses
            (bus_name, source, destination, travel_date, departure, seats, fare)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, buses)
    conn.commit()
    conn.close()

def login_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return wrapper

@app.route("/")
def index():
    conn = get_db()
    buses = conn.execute("SELECT * FROM buses ORDER BY travel_date, departure").fetchall()
    conn.close()
    return render_template("index.html", buses=buses)

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form["name"].strip()
        email = request.form["email"].strip().lower()
        password = request.form["password"]

        if not name or not email or len(password) < 6:
            flash("Enter valid details. Password must be at least 6 characters.")
            return redirect(url_for("register"))

        conn = get_db()
        try:
            conn.execute(
                "INSERT INTO users (name, email, password) VALUES (?, ?, ?)",
                (name, email, generate_password_hash(password))
            )
            conn.commit()
            flash("Registration successful. Please login.")
            return redirect(url_for("login"))
        except sqlite3.IntegrityError:
            flash("Email already registered.")
        finally:
            conn.close()
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"].strip().lower()
        password = request.form["password"]
        conn = get_db()
        user = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        conn.close()

        if user and check_password_hash(user["password"], password):
            session["user_id"] = user["id"]
            session["user_name"] = user["name"]
            return redirect(url_for("index"))

        flash("Invalid email or password.")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))

@app.route("/book/<int:bus_id>", methods=["GET", "POST"])
@login_required
def book(bus_id):
    conn = get_db()
    bus = conn.execute("SELECT * FROM buses WHERE id = ?", (bus_id,)).fetchone()

    if not bus:
        conn.close()
        return "Bus not found", 404

    if request.method == "POST":
        passenger_name = request.form["passenger_name"].strip()
        try:
            seats = int(request.form["seats"])
        except ValueError:
            seats = 0

        if not passenger_name or seats < 1:
            flash("Enter a valid passenger name and seat count.")
        elif seats > bus["seats"]:
            flash("Not enough seats available.")
        else:
            total = seats * bus["fare"]
            conn.execute(
                """INSERT INTO bookings
                   (user_id, bus_id, passenger_name, seats, total_fare)
                   VALUES (?, ?, ?, ?, ?)""",
                (session["user_id"], bus_id, passenger_name, seats, total)
            )
            conn.execute(
                "UPDATE buses SET seats = seats - ? WHERE id = ?",
                (seats, bus_id)
            )
            conn.commit()
            conn.close()
            return redirect(url_for("my_bookings"))

    conn.close()
    return render_template("book.html", bus=bus)

@app.route("/bookings")
@login_required
def my_bookings():
    conn = get_db()
    bookings = conn.execute("""
        SELECT bookings.*, buses.bus_name, buses.source, buses.destination,
               buses.travel_date, buses.departure
        FROM bookings
        JOIN buses ON bookings.bus_id = buses.id
        WHERE bookings.user_id = ?
        ORDER BY bookings.booking_time DESC
    """, (session["user_id"],)).fetchall()
    conn.close()
    return render_template("bookings.html", bookings=bookings)

@app.route("/cancel/<int:booking_id>", methods=["POST"])
@login_required
def cancel(booking_id):
    conn = get_db()
    booking = conn.execute(
        "SELECT * FROM bookings WHERE id = ? AND user_id = ?",
        (booking_id, session["user_id"])
    ).fetchone()

    if booking:
        conn.execute(
            "UPDATE buses SET seats = seats + ? WHERE id = ?",
            (booking["seats"], booking["bus_id"])
        )
        conn.execute("DELETE FROM bookings WHERE id = ?", (booking_id,))
        conn.commit()
        flash("Booking cancelled successfully.")
    else:
        flash("Booking not found.")
    conn.close()
    return redirect(url_for("my_bookings"))

if __name__ == "__main__":
    init_db()
    app.run(debug=True)
