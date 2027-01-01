
import os
from datetime import datetime
from functools import wraps

from flask import (
    Flask, render_template, request,
    redirect, url_for, session, flash
)
from werkzeug.security import generate_password_hash, check_password_hash
import pymysql
from pymysql.cursors import DictCursor
from dotenv import load_dotenv

# Load .env from the same folder as app.py
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ENV_PATH = os.path.join(BASE_DIR, ".env")
load_dotenv(ENV_PATH, override=False)

app = Flask(__name__)
app.secret_key = os.getenv(
    "SECRET_KEY",
    "change-this-development-key"
)


# DATABASE CONNECTION

def get_db():
    """Create a verified TLS connection to the TiDB Cloud database."""
    db_host = os.getenv("DB_HOST", "").strip()
    db_name = os.getenv("DB_NAME", "sih26089_coop").strip()
    db_user = os.getenv("DB_USER", "root").strip()
    db_password = os.getenv("DB_PASSWORD", "")
    db_port = int(os.getenv("DB_PORT", "4000"))
    ca_path = "/etc/secrets/Isrgootx1.pem"

    if not db_host:
        raise RuntimeError(
            "DB_HOST is missing. Set DB_HOST to the TiDB Cloud Gateway Address in Render Environment."
        )

    if db_host.lower() in ("localhost", "127.0.0.1"):
        raise RuntimeError(
            "DB_HOST is set to localhost. Replace it with the TiDB Cloud Gateway Address in Render Environment."
        )

    if not os.path.isfile(ca_path):
        raise FileNotFoundError(
            "TiDB SSL certificate not found at " + ca_path +
            ". Check the Render Secret File name and path."
        )

    return pymysql.connect(
        host=db_host,
        port=db_port,
        user=db_user,
        password=db_password,
        database=db_name,
        ssl_ca=ca_path,
        ssl_verify_cert=True,
        ssl_verify_identity=True,
        cursorclass=DictCursor,
        autocommit=True,
        connect_timeout=20,
        read_timeout=30,
        write_timeout=30
    )


# LOGIN REQUIRED
def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("user_id"):
            flash("Please log in first.", "warning")
            return redirect(url_for("login"))

        return fn(*args, **kwargs)

    return wrapper


# ROLE REQUIRED
def role_required(*roles):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            if not session.get("user_id"):
                return redirect(url_for("login"))

            if session.get("role") not in roles:
                flash(
                    "You do not have permission to view that page.",
                    "danger"
                )
                return redirect(url_for("home"))

            return fn(*args, **kwargs)

        return wrapper

    return decorator


@app.context_processor
def inject_user():
    return {"current_user": session}


# HOME PAGE
@app.route("/")
def home():
    db = get_db()

    try:
        with db.cursor() as cur:

            cur.execute("SELECT DATABASE() AS db")
            print("FLASK ACTUAL DATABASE:", cur.fetchone())

            cur.execute(
                "SELECT * FROM services ORDER BY name"
            )
            services = cur.fetchall()

            cur.execute("""
                SELECT w.id, u.name, w.primary_skill,
                       w.city, w.rating
                FROM workers w
                JOIN users u ON u.id = w.user_id
                WHERE w.verified = 1
                ORDER BY w.rating DESC
                LIMIT 4
            """)
            workers = cur.fetchall()

        return render_template(
            "index.html",
            services=services,
            workers=workers
        )

    finally:
        db.close()


# REGISTER
@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        phone = request.form.get("phone", "").strip()
        password = request.form.get("password", "")
        role = request.form.get("role", "customer")

        if role not in ("customer", "worker"):
            role = "customer"

        if not all([name, email, phone, password]) or len(password) < 6:
            flash(
                "Fill all fields. Password must contain at least 6 characters.",
                "danger"
            )
            return redirect(url_for("register"))

        db = get_db()

        try:
            with db.cursor() as cur:

                cur.execute("""
                    INSERT INTO users
                    (name, email, phone, password_hash, role)
                    VALUES (%s, %s, %s, %s, %s)
                """, (
                    name,
                    email,
                    phone,
                    generate_password_hash(password),
                    role
                ))

                uid = cur.lastrowid

                if role == "worker":
                    cur.execute("""
                        INSERT INTO workers
                        (user_id, primary_skill, experience,
                         city, pincode, bio)
                        VALUES (%s, %s, %s, %s, %s, %s)
                    """, (
                        uid,
                        request.form.get("skill", "").strip(),
                        request.form.get("experience", 0) or 0,
                        request.form.get("city", "").strip(),
                        request.form.get("pincode", "").strip(),
                        request.form.get("bio", "").strip()
                    ))

            flash(
                "Account created. Worker accounts need cooperative verification.",
                "success"
            )
            return redirect(url_for("login"))

        except pymysql.err.IntegrityError:
            flash(
                "Email or phone number is already registered.",
                "danger"
            )

        finally:
            db.close()

    return render_template("register.html")


# LOGIN
@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        identity = request.form.get("identity", "").strip()
        password = request.form.get("password", "")

        db = get_db()

        try:
            with db.cursor() as cur:
                cur.execute("""
                    SELECT * FROM users
                    WHERE email = %s OR phone = %s
                """, (identity.lower(), identity))

                user = cur.fetchone()

        finally:
            db.close()

        if user and check_password_hash(
            user["password_hash"], password
        ):
            session.clear()

            session.update(
                user_id=user["id"],
                name=user["name"],
                role=user["role"]
            )

            return redirect(url_for("dashboard"))

        flash(
            "Invalid email/phone or password.",
            "danger"
        )

    return render_template("login.html")


# LOGOUT
@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("home"))


# DASHBOARD
@app.route("/dashboard")
@login_required
def dashboard():

    role = session["role"]
    db = get_db()
    data = {}

    try:
        with db.cursor() as cur:

            if role == "customer":

                cur.execute("""
                    SELECT b.*, s.name AS service_name,
                           u.name AS worker_name
                    FROM bookings b
                    JOIN services s ON s.id = b.service_id
                    LEFT JOIN workers w ON w.id = b.worker_id
                    LEFT JOIN users u ON u.id = w.user_id
                    WHERE b.customer_id = %s
                    ORDER BY b.created_at DESC
                """, (session["user_id"],))

                data["bookings"] = cur.fetchall()

            elif role == "worker":

                cur.execute(
                    "SELECT id FROM workers WHERE user_id = %s",
                    (session["user_id"],)
                )

                worker = cur.fetchone()
                data["worker"] = worker

                if worker:
                    cur.execute("""
                        SELECT b.*, s.name AS service_name,
                               u.name AS customer_name
                        FROM bookings b
                        JOIN services s ON s.id = b.service_id
                        JOIN users u ON u.id = b.customer_id
                        WHERE b.worker_id = %s
                        ORDER BY b.created_at DESC
                    """, (worker["id"],))

                    data["bookings"] = cur.fetchall()

            else:

                cur.execute(
                    "SELECT COUNT(*) AS total FROM bookings"
                )
                data["total_bookings"] = cur.fetchone()["total"]

                cur.execute(
                    "SELECT COUNT(*) AS total FROM workers WHERE verified = 0"
                )
                data["pending_workers"] = cur.fetchone()["total"]

                cur.execute(
                    "SELECT COUNT(*) AS total FROM users WHERE role = 'customer'"
                )
                data["customers"] = cur.fetchone()["total"]

    finally:
        db.close()

    return render_template("dashboard.html", data=data)


# BOOK SERVICE
@app.route("/book/<int:service_id>", methods=["GET", "POST"])
@role_required("customer")
def book(service_id):

    db = get_db()

    try:
        with db.cursor() as cur:

            cur.execute(
                "SELECT * FROM services WHERE id = %s",
                (service_id,)
            )

            service = cur.fetchone()

            if not service:
                flash("Service not found.", "danger")
                return redirect(url_for("home"))

            if request.method == "POST":

                date = request.form.get("booking_date")
                address = request.form.get("address", "").strip()
                city = request.form.get("city", "").strip()
                pincode = request.form.get("pincode", "").strip()
                urgency = request.form.get("urgency", "standard")
                notes = request.form.get("notes", "").strip()

                if not all([date, address, city, pincode]):
                    flash(
                        "Please complete the date and location fields.",
                        "danger"
                    )

                else:

                    cur.execute("""
                        SELECT id FROM workers
                        WHERE verified = 1
                        AND primary_skill = %s
                        AND city = %s
                        AND available = 1
                        ORDER BY rating DESC
                        LIMIT 1
                    """, (service["name"], city))

                    match = cur.fetchone()
                    worker_id = match["id"] if match else None

                    cur.execute("""
                        INSERT INTO bookings
                        (customer_id, worker_id, service_id,
                         booking_date, address, city, pincode,
                         urgency, notes, status)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    """, (
                        session["user_id"],
                        worker_id,
                        service_id,
                        date,
                        address,
                        city,
                        pincode,
                        urgency,
                        notes,
                        "Assigned" if worker_id else "Searching"
                    ))

                    flash(
                        "Booking submitted successfully.",
                        "success"
                    )

                    return redirect(url_for("dashboard"))

    finally:
        db.close()

    return render_template("book.html", service=service)


# WORKER AVAILABILITY
@app.route("/worker/availability", methods=["POST"])
@role_required("worker")
def worker_availability():

    db = get_db()

    try:
        with db.cursor() as cur:
            cur.execute("""
                UPDATE workers
                SET available = %s
                WHERE user_id = %s
            """, (
                1 if request.form.get("available") == "1" else 0,
                session["user_id"]
            ))

    finally:
        db.close()

    flash("Availability updated.", "success")
    return redirect(url_for("dashboard"))


# UPDATE BOOKING STATUS
@app.route("/booking/<int:booking_id>/status", methods=["POST"])
@role_required("worker", "admin")
def update_booking(booking_id):

    status = request.form.get("status")

    allowed = [
        "Accepted",
        "On the way",
        "In progress",
        "Completed",
        "Cancelled"
    ]

    if status not in allowed:
        flash("Invalid status.", "danger")
        return redirect(url_for("dashboard"))

    db = get_db()

    try:
        with db.cursor() as cur:

            if session["role"] == "worker":

                cur.execute(
                    "SELECT id FROM workers WHERE user_id = %s",
                    (session["user_id"],)
                )

                worker = cur.fetchone()

                cur.execute("""
                    UPDATE bookings
                    SET status = %s
                    WHERE id = %s AND worker_id = %s
                """, (
                    status,
                    booking_id,
                    worker["id"] if worker else -1
                ))

            else:

                cur.execute("""
                    UPDATE bookings
                    SET status = %s
                    WHERE id = %s
                """, (status, booking_id))

    finally:
        db.close()

    flash("Booking status updated.", "success")
    return redirect(url_for("dashboard"))


# ADMIN WORKERS
@app.route("/admin/workers")
@role_required("admin")
def admin_workers():

    db = get_db()

    try:
        with db.cursor() as cur:
            cur.execute("""
                SELECT w.*, u.name, u.email, u.phone
                FROM workers w
                JOIN users u ON u.id = w.user_id
                ORDER BY w.verified, u.name
            """)

            workers = cur.fetchall()

    finally:
        db.close()

    return render_template(
        "admin_workers.html",
        workers=workers
    )


# VERIFY WORKER
@app.route("/admin/worker/<int:worker_id>/verify", methods=["POST"])
@role_required("admin")
def verify_worker(worker_id):

    db = get_db()

    try:
        with db.cursor() as cur:
            cur.execute(
                "UPDATE workers SET verified = 1 WHERE id = %s",
                (worker_id,)
            )

    finally:
        db.close()

    flash("Worker verified.", "success")
    return redirect(url_for("admin_workers"))


# RATE WORKER
@app.route("/rate/<int:booking_id>", methods=["POST"])
@role_required("customer")
def rate(booking_id):

    try:
        rating = max(
            1,
            min(5, int(request.form.get("rating", 5)))
        )
    except (ValueError, TypeError):
        rating = 5

    review = request.form.get("review", "").strip()

    db = get_db()

    try:
        with db.cursor() as cur:

            cur.execute("""
                SELECT worker_id
                FROM bookings
                WHERE id = %s
                AND customer_id = %s
                AND status = 'Completed'
            """, (
                booking_id,
                session["user_id"]
            ))

            booking = cur.fetchone()

            if booking and booking["worker_id"]:

                cur.execute("""
                    INSERT INTO reviews
                    (booking_id, customer_id, worker_id, rating, review)
                    VALUES (%s, %s, %s, %s, %s)
                """, (
                    booking_id,
                    session["user_id"],
                    booking["worker_id"],
                    rating,
                    review
                ))

                cur.execute("""
                    UPDATE workers
                    SET rating = (
                        SELECT AVG(rating)
                        FROM reviews
                        WHERE worker_id = %s
                    )
                    WHERE id = %s
                """, (
                    booking["worker_id"],
                    booking["worker_id"]
                ))

                flash("Thank you for your feedback.", "success")

            else:
                flash(
                    "Only completed bookings with an assigned worker can be rated.",
                    "warning"
                )

    finally:
        db.close()

    return redirect(url_for("dashboard"))


# RUN APPLICATION
if __name__ == "__main__":
    print("PROJECT DATABASE:", os.getenv("DB_NAME"))
    print("ENV FILE:", ENV_PATH)

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True
    )
