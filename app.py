import re
import os
import sqlite3
import smtplib
import ssl
import io
import base64
from pathlib import Path
from email.message import EmailMessage
from PIL import Image, ImageOps
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from datetime import date, timedelta
from functools import wraps
from flask import Flask, Response, flash, redirect, render_template, request, session, url_for
from werkzeug.utils import secure_filename
from database import initialize_database
from password_security import hash_password, verify_password
from email_config import load_smtp_credentials

app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "development-only-key")
app.config["MAX_CONTENT_LENGTH"] = 3 * 1024 * 1024
app.config["UPLOAD_FOLDER"] = Path(app.static_folder) / "uploads"

def db():
    connection = initialize_database()
    connection.row_factory = sqlite3.Row
    return connection

'''DEMO_SEED_BLOCK_START
def ensure_demo_accounts():
    """Keep the documented local test accounts available for development."""
    connection = db()
    demo_accounts = [
        ("System Administrator", "ADMIN-001", "admin@aclcbukidnon.com", "Admin@123", "Admin"),
        ("Sample Student", "02-00-0001", "student@aclcbukidnon.com", "Student@123", "Student"),
    ]
    for name, id_number, email, password, account_type in demo_accounts:
        connection.execute("""INSERT INTO users (name,id_number,email,password,account_type)
            VALUES (?,?,?,?,?) ON CONFLICT(email) DO UPDATE SET
            name=excluded.name, id_number=excluded.id_number,
            password=excluded.password, account_type=excluded.account_type""",
            (name, id_number, email, hash_password(password), account_type))
    student = connection.execute("SELECT id,name FROM users WHERE email=?", ("student@aclcbukidnon.com",)).fetchone()
    if connection.execute("SELECT COUNT(*) FROM bookings").fetchone()[0] == 0 and student:
        examples = [
            ("Academic Concerns", "Pending", 20, "BSIT", "2A", "09:00 AM"),
            ("Mental Health Support", "Approved", 21, "BSBA", "3B", "10:00 AM"),
            ("Career Guidance", "Pending", 19, "BSIT", "1C", "01:00 PM"),
            ("Personal Issues", "Declined", 22, "BSBA", "4A", "02:00 PM"),
            ("Financial Stress", "Cancelled", 20, "BSIT", "2B", "03:00 PM"),
        ]
        for offset, (reason, status, age, course, section, time) in enumerate(examples, 1):
            connection.execute("""INSERT INTO bookings
                (user_id,name,age,gender,course,year_level,section,date,time,place,reason,status)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
                (student["id"], student["name"], age, "Prefer not to say", course, section[:1], section,
                 (date.today() + timedelta(days=offset)).isoformat(), time, "Counseling Office", reason, status))
    sample_names = ["Jason Chen", "Jorseam Rodillon", "Kent Aguirre", "John Derick Solano", "Richwell Genilla", "Vincent Amoro", "Ivan Alimas"]
    demo_student_ids = []
    for index, name in enumerate(sample_names, 1):
        email = f"student{index}@aclcbukidnon.com"
        connection.execute("""INSERT INTO users (name,id_number,email,password,account_type)
            VALUES (?,?,?,?,?) ON CONFLICT(email) DO UPDATE SET name=excluded.name""",
            (name, f"02-00-{index:04d}", email, hash_password("Student@123"), "Student"))
        demo_student_ids.append(connection.execute("SELECT id FROM users WHERE email=?", (email,)).fetchone()[0])
    demo_booking_count = connection.execute("SELECT COUNT(*) FROM bookings WHERE user_id IN (%s)" % ",".join("?" * len(demo_student_ids)), demo_student_ids).fetchone()[0]
    if demo_booking_count < len(sample_names):
        reasons = ["Academic Concerns", "Mental Health Support", "Career Guidance", "Personal Issues", "Financial Stress", "Other", "Academic Concerns"]
        statuses = ["Pending", "Approved", "Pending", "Approved", "Declined", "Cancelled", "Pending"]
        for index, user_id in enumerate(demo_student_ids):
            exists = connection.execute("SELECT 1 FROM bookings WHERE user_id=?", (user_id,)).fetchone()
            if not exists:
                name = sample_names[index]
                section = f"{(index % 4) + 1}{chr(65 + index % 4)}"
                connection.execute("""INSERT INTO bookings (user_id,name,age,gender,course,year_level,section,date,time,place,reason,status)
                    VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""", (user_id, name, 19 + index % 4, "Prefer not to say", "BSIT", section[:1], section,
                    (date.today() + timedelta(days=index + 1)).isoformat(), "09:00 AM", "Counseling Office", reasons[index], statuses[index]))
    staff_names = ["Maria Santos", "Daniel Reyes", "Angela Cruz"]
    for index, name in enumerate(staff_names, 1):
        email = f"staff{index}@aclcbukidnon.com"
        connection.execute("""INSERT INTO users (name,id_number,email,password,account_type)
            VALUES (?,?,?,?,?) ON CONFLICT(email) DO UPDATE SET name=excluded.name, account_type='Staff'""",
            (name, f"STAFF-{index:03d}", email, hash_password("Staff@123"), "Staff"))
        staff_id = connection.execute("SELECT id FROM users WHERE email=?", (email,)).fetchone()[0]
        if not connection.execute("SELECT 1 FROM bookings WHERE user_id=?", (staff_id,)).fetchone():
            staff_reasons = ["Workplace Support", "Career Guidance", "Personal Issues"]
            connection.execute("""INSERT INTO bookings (user_id,name,age,gender,course,year_level,section,date,time,place,reason,status)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""", (staff_id, name, 30 + index, "Prefer not to say", "Staff", "Staff", "Staff",
                (date.today() + timedelta(days=index + 2)).isoformat(), "02:00 PM", "Counseling Office", staff_reasons[index - 1], "Pending"))
        else:
            connection.execute("UPDATE bookings SET reason=? WHERE user_id=? AND reason='Workplace Support'", (["Workplace Support", "Career Guidance", "Personal Issues"][index - 1], staff_id))
    connection.commit()
    connection.close()

ensure_demo_accounts()
DEMO_SEED_BLOCK_END'''

def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            flash("Please sign in to continue.", "warning")
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped

def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        connection = db()
        user = connection.execute("SELECT account_type FROM users WHERE id=?", (session["user_id"],)).fetchone()
        connection.close()
        if not user or user["account_type"].lower() != "admin":
            flash("Admin access is required.", "error")
            return redirect(url_for("dashboard"))
        return view(*args, **kwargs)
    return wrapped

def current_user():
    if "user_id" not in session:
        return None
    connection = db()
    user = connection.execute("SELECT * FROM users WHERE id=?", (session["user_id"],)).fetchone()
    connection.close()
    return user

@app.context_processor
def global_data():
    is_admin = False
    is_staff = False
    if session.get("user_id"):
        connection = db()
        user = connection.execute("SELECT account_type FROM users WHERE id=?", (session["user_id"],)).fetchone()
        connection.close()
        is_admin = bool(user and user["account_type"].lower() == "admin")
        is_staff = bool(user and user["account_type"].lower() == "staff")
    user_course = ""
    if session.get("user_id") and not is_admin and not is_staff:
        connection = db()
        course_row = connection.execute("SELECT course FROM users WHERE id=?", (session["user_id"],)).fetchone()
        connection.close()
        user_course = (course_row["course"] or "").upper() if course_row else ""
    return {"today": date.today().isoformat(), "is_admin": is_admin, "is_staff": is_staff, "user_course": user_course}

@app.get("/course-theme.css")
def course_theme_css():
    user = current_user()
    if user and user["account_type"].lower() == "student" and (user["course"] or "").upper() == "BSBA":
        return Response(".topbar{border-bottom-color:#e3b72f!important}", mimetype="text/css")
    return Response("", mimetype="text/css")

@app.route("/")
def index():
    return redirect(url_for("dashboard" if "user_id" in session else "login"))

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        connection = db()
        user = connection.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        connection.close()
        if user and verify_password(request.form.get("password", ""), user["password"]):
            session["user_id"] = user["id"]
            session["user_name"] = user["name"]
            role = user["account_type"].lower()
            return redirect(url_for("admin_dashboard" if role == "admin" else "staff_dashboard" if role == "staff" else "dashboard"))
        flash("The email or password is incorrect.", "error")
    return render_template("login.html")

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name, id_number = request.form.get("name", "").strip(), request.form.get("id_number", "").strip()
        email, password = request.form.get("email", "").strip().lower(), request.form.get("password", "")
        account_type = request.form.get("account_type", "Student").strip().title()
        course = request.form.get("course", "").strip().upper()
        if not all((name, id_number, email, password)):
            flash("Please complete every field.", "error")
        elif not re.fullmatch(r"[A-Za-z0-9._%+-]+@aclcbukidnon\.com", email):
            flash("Use your ACLC Bukidnon school email.", "error")
        elif account_type not in {"Student", "Staff"}:
            flash("Please select a valid account role.", "error")
        elif account_type == "Student" and course not in {"BSIT", "BSBA"}:
            flash("Select BSIT or BSBA as your course.", "error")
        elif len(password) < 8:
            flash("Your password must be at least 8 characters.", "error")
        else:
            connection = db()
            try:
                connection.execute("INSERT INTO users (name,id_number,email,password,account_type,course) VALUES (?,?,?,?,?,?)", (name, id_number, email, hash_password(password), account_type, course if account_type == "Student" else "Staff"))
                connection.commit()
                flash("Account created. You can now sign in.", "success")
                return redirect(url_for("login"))
            except sqlite3.IntegrityError:
                flash("That email is already registered.", "error")
            finally:
                connection.close()
    return render_template("register.html")

@app.route("/dashboard", methods=["GET", "POST"])
@login_required
def dashboard():
    user_check = current_user()
    if user_check and user_check["account_type"].lower() == "admin":
        return redirect(url_for("admin_dashboard"))
    if user_check and user_check["account_type"].lower() == "staff":
        return redirect(url_for("staff_dashboard"))
    connection = db()
    user = connection.execute("SELECT * FROM users WHERE id = ?", (session["user_id"],)).fetchone()
    if request.method == "POST":
        fields = {key: request.form.get(key, "").strip() for key in ("age", "gender", "course", "section", "date", "time", "reason")}
        if not all(fields.values()) or not fields["age"].isdigit() or int(fields["age"]) < 1:
            flash("Please complete the form with a valid age.", "error")
        elif fields["date"] < date.today().isoformat():
            flash("Please choose a future appointment date.", "error")
        else:
            connection.execute("""INSERT INTO bookings (user_id,name,age,gender,course,year_level,section,date,time,place,reason,status) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""", (user["id"], user["name"], int(fields["age"]), fields["gender"], fields["course"], fields["section"][:1], fields["section"], fields["date"], fields["time"], "Counseling Office", fields["reason"], "Pending"))
            connection.commit()
            connection.close()
            flash("Appointment request submitted successfully.", "success")
            return redirect(url_for("history"))
    connection.close()
    return render_template("dashboard.html", user=user, course=(user["course"] or "").upper())

@app.route("/staff-dashboard", methods=["GET", "POST"])
@login_required
def staff_dashboard():
    user = current_user()
    if user["account_type"].lower() == "admin":
        return redirect(url_for("admin_dashboard"))
    if user["account_type"].lower() != "staff":
        return redirect(url_for("dashboard"))
    connection = db()
    if request.method == "POST":
        fields = {key: request.form.get(key, "").strip() for key in ("age", "gender", "date", "time", "reason")}
        if not all(fields.values()) or not fields["age"].isdigit() or int(fields["age"]) < 1:
            flash("Please complete the form with a valid age.", "error")
        elif fields["date"] < date.today().isoformat():
            flash("Please choose a future appointment date.", "error")
        else:
            connection.execute("""INSERT INTO bookings (user_id,name,age,gender,course,year_level,section,date,time,place,reason,status)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""", (user["id"], user["name"], int(fields["age"]), fields["gender"], "Staff", "Staff", "Staff", fields["date"], fields["time"], "Counseling Office", fields["reason"], "Pending"))
            connection.commit()
            connection.close()
            flash("Appointment request submitted successfully.", "success")
            return redirect(url_for("history"))
    connection.close()
    return render_template("staff_dashboard.html", user=user)

@app.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    user = current_user()
    if user["account_type"].lower() == "admin":
        return redirect(url_for("admin_dashboard"))
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        id_number = request.form.get("id_number", "").strip()
        email = request.form.get("email", "").strip().lower()
        age_text = request.form.get("age", "").strip()
        birthday = request.form.get("birthday", "").strip()
        course = request.form.get("course", "").strip()
        section = request.form.get("section", "").strip()
        cropped_photo = request.form.get("cropped_photo", "")
        if not all((name, id_number, email, age_text, birthday)) or not age_text.isdigit() or not re.fullmatch(r"[A-Za-z0-9._%+-]+@aclcbukidnon\.com", email):
            flash("Enter valid profile details, age, birthday, and ACLC Bukidnon email.", "error")
        else:
            connection = db()
            try:
                photo_name = user["profile_photo"] if "profile_photo" in user.keys() else None
                if cropped_photo:
                    import re as regex
                    match = regex.fullmatch(r"data:image/(png|jpeg|webp);base64,([A-Za-z0-9+/=]+)", cropped_photo)
                    if not match:
                        flash("Please select and crop a valid PNG, JPG, or WEBP photo.", "error")
                        return redirect(url_for("profile", edit=1))
                    import base64
                    image_bytes = base64.b64decode(match.group(2), validate=True)
                    app.config["UPLOAD_FOLDER"].mkdir(parents=True, exist_ok=True)
                    photo_name = f"profile_{user['id']}.jpg"
                    image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
                    image = ImageOps.fit(image, (512, 512), method=Image.Resampling.LANCZOS)
                    image.save(app.config["UPLOAD_FOLDER"] / photo_name, format="JPEG", quality=90)
                    try:
                        connection.execute("ALTER TABLE users ADD COLUMN profile_photo TEXT")
                    except sqlite3.OperationalError:
                        pass
                try:
                    connection.execute("UPDATE users SET name=?, id_number=?, email=?, profile_photo=?, age=?, birthday=?, course=?, section=? WHERE id=?", (name, id_number, email, photo_name, int(age_text), birthday, course, section, user["id"]))
                except sqlite3.OperationalError:
                    try:
                        connection.execute("ALTER TABLE users ADD COLUMN profile_photo TEXT")
                    except sqlite3.OperationalError:
                        pass
                    connection.execute("UPDATE users SET name=?, id_number=?, email=?, profile_photo=?, age=?, birthday=?, course=?, section=? WHERE id=?", (name, id_number, email, photo_name, int(age_text), birthday, course, section, user["id"]))
                connection.commit()
                session["user_name"] = name
                flash("Your profile was updated.", "success")
                return redirect(url_for("profile"))
            except sqlite3.IntegrityError:
                flash("That email address is already in use.", "error")
            finally:
                connection.close()
    return render_template("profile.html", user=current_user(), editing=request.args.get("edit") == "1")

@app.route("/history")
@login_required
def history():
    user_check = current_user()
    if user_check and user_check["account_type"].lower() == "admin":
        return redirect(url_for("admin_dashboard"))
    connection = db()
    bookings = connection.execute("SELECT * FROM bookings WHERE user_id = ? ORDER BY id DESC", (session["user_id"],)).fetchall()
    connection.close()
    return render_template("history.html", bookings=bookings)

@app.route("/admin")
@admin_required
def admin_dashboard():
    connection = db()
    bookings = connection.execute("SELECT bookings.date || ' · ' || bookings.time AS date, bookings.*, users.email AS student_email FROM bookings JOIN users ON users.id=bookings.user_id ORDER BY bookings.id DESC LIMIT 7").fetchall()
    users = connection.execute("SELECT id,name,email,account_type FROM users ORDER BY id").fetchall()
    stats = {
        "total": connection.execute("SELECT COUNT(*) FROM bookings").fetchone()[0],
        "pending": connection.execute("SELECT COUNT(*) FROM bookings WHERE status='Pending'").fetchone()[0],
        "approved": connection.execute("SELECT COUNT(*) FROM bookings WHERE status='Approved'").fetchone()[0],
        "declined": connection.execute("SELECT COUNT(*) FROM bookings WHERE status IN ('Declined','Cancelled')").fetchone()[0],
    }
    connection.close()
    return render_template("admin.html", bookings=bookings, users=users, stats=stats)

@app.route("/admin/bookings")
@admin_required
def admin_bookings():
    group = request.args.get("type", "student").lower()
    account_type = "Staff" if group == "staff" else "Student"
    connection = db()
    bookings = connection.execute("""SELECT bookings.*, users.email AS student_email, users.account_type
        FROM bookings JOIN users ON users.id=bookings.user_id
        WHERE users.account_type=? ORDER BY bookings.id DESC""", (account_type,)).fetchall()
    connection.close()
    return render_template("admin_bookings.html", bookings=bookings, group=group)

@app.route("/admin/cancellations")
@admin_required
def admin_cancellations():
    connection = db()
    bookings = connection.execute("""SELECT bookings.*, users.email AS student_email, users.account_type
        FROM bookings JOIN users ON users.id=bookings.user_id
        WHERE bookings.status IN ('Cancelled','Declined','Rescheduled') ORDER BY bookings.id DESC""").fetchall()
    connection.close()
    return render_template("admin_bookings.html", bookings=bookings, group="all", cancellations=True)

@app.route("/admin/statistics")
@admin_required
def admin_statistics():
    connection = db()
    by_year = connection.execute("SELECT year_level, COUNT(*) AS total FROM bookings GROUP BY year_level ORDER BY year_level").fetchall()
    student_total = connection.execute("SELECT COUNT(*) FROM bookings JOIN users ON users.id=bookings.user_id WHERE users.account_type='Student'").fetchone()[0]
    staff_total = connection.execute("SELECT COUNT(*) FROM bookings JOIN users ON users.id=bookings.user_id WHERE users.account_type='Staff'").fetchone()[0]
    overall = connection.execute("SELECT COUNT(*) FROM bookings").fetchone()[0]
    reasons = connection.execute("SELECT reason, COUNT(*) AS total FROM bookings GROUP BY reason ORDER BY total DESC").fetchall()
    student_reasons = connection.execute("SELECT reason, COUNT(*) AS total FROM bookings JOIN users ON users.id=bookings.user_id WHERE users.account_type='Student' GROUP BY reason ORDER BY total DESC").fetchall()
    staff_reasons = connection.execute("SELECT reason, COUNT(*) AS total FROM bookings JOIN users ON users.id=bookings.user_id WHERE users.account_type='Staff' GROUP BY reason ORDER BY total DESC").fetchall()
    year_reason_rows = {}
    for year in range(1, 5):
        year_reason_rows[year] = connection.execute("""SELECT reason, COUNT(*) AS total FROM bookings
            JOIN users ON users.id=bookings.user_id WHERE users.account_type='Student'
            AND year_level=? GROUP BY reason ORDER BY total DESC""", (str(year),)).fetchall()
    connection.close()
    def make_chart(rows, title):
        if not rows:
            return ""
        labels, values = [row["reason"] for row in rows], [row["total"] for row in rows]
        colors = ["#16006b", "#0b5fa5", "#f2c94c", "#27ae60", "#e67e22", "#b42318"][:len(labels)]
        figure, axis = plt.subplots(figsize=(9, 5.5))
        wedges, labels_text, percentages = axis.pie(values, labels=None, autopct="%1.0f%%", startangle=90, colors=colors, shadow=True, pctdistance=1.12, textprops={"color": "#17324d", "fontsize": 11})
        for percentage in percentages:
            percentage.set_fontsize(15)
            percentage.set_fontweight("bold")
        axis.set_title("")
        axis.axis("equal")
        axis.legend(wedges, labels, title="Reasons", loc="center left", bbox_to_anchor=(1.02, 0.5), frameon=False)
        image = io.BytesIO()
        figure.savefig(image, format="png", dpi=150, bbox_inches="tight", facecolor="white")
        plt.close(figure)
        return base64.b64encode(image.getvalue()).decode("ascii")
    year_rows = [{"reason": f"Year {row['year_level']}", "total": row["total"]} for row in by_year]
    year_stats = {year: {"chart": make_chart(rows, f"Year {year} Appointments by Reason"), "total": sum(row["total"] for row in rows), "common": rows[0] if rows else None} for year, rows in year_reason_rows.items()}
    return render_template("admin_statistics.html", by_year=by_year, student_total=student_total, staff_total=staff_total, overall=overall, year_stats=year_stats,
                           year_chart=make_chart(year_rows, "Students by Year Level"), student_chart=make_chart(student_reasons, "Student Appointments by Reason"), staff_chart=make_chart(staff_reasons, "Staff Appointments by Reason"),
                           common_year=year_rows[0] if year_rows else None, common_student=student_reasons[0] if student_reasons else None, common_staff=staff_reasons[0] if staff_reasons else None)

@app.get("/admin/statistics/export")
@admin_required
def export_statistics():
    connection = db()
    reasons = connection.execute("SELECT reason, COUNT(*) AS total FROM bookings GROUP BY reason ORDER BY total DESC").fetchall()
    connection.close()
    figure, axis = plt.subplots(figsize=(8, 6))
    if reasons:
        labels = [row["reason"] for row in reasons]
        values = [row["total"] for row in reasons]
        colors = ["#16006b", "#0b5fa5", "#f2c94c", "#27ae60", "#e67e22", "#b42318"][:len(labels)]
        axis.pie(values, labels=labels, autopct="%1.0f%%", startangle=90, colors=colors)
    axis.set_title("AMA SCAS - Appointments by Reason")
    axis.axis("equal")
    downloads = Path.home() / "Downloads"
    downloads.mkdir(parents=True, exist_ok=True)
    output_file = downloads / "ama_scas_statistics.pdf"
    with PdfPages(output_file) as pdf:
        pdf.savefig(figure, bbox_inches="tight")
    plt.close(figure)
    flash(f"Statistics exported to {output_file}.", "success")
    return redirect(url_for("admin_statistics"))

def send_student_notice(receiver, subject, message):
    email, password = load_smtp_credentials()
    mail = EmailMessage()
    mail["Subject"] = subject
    mail["From"] = email
    mail["To"] = receiver
    mail.set_content(message)
    context = ssl.create_default_context()
    with smtplib.SMTP_SSL("smtp.gmail.com", 465, context=context, timeout=15) as smtp:
        smtp.login(email, password)
        smtp.send_message(mail)

@app.post("/admin/booking/<int:booking_id>/status")
@admin_required
def update_booking_status(booking_id):
    status = request.form.get("status", "Pending")
    if status not in {"Pending", "Approved", "Declined", "Cancelled", "Rescheduled"}:
        flash("Invalid appointment status.", "error")
        return redirect(url_for("admin_dashboard"))
    connection = db()
    booking = connection.execute("""SELECT bookings.*, users.email FROM bookings
        JOIN users ON users.id=bookings.user_id WHERE bookings.id=?""", (booking_id,)).fetchone()
    if booking:
        connection.execute("UPDATE bookings SET status=? WHERE id=?", (status, booking_id))
        connection.commit()
    connection.close()
    if not booking:
        flash("Booking not found.", "error")
    else:
        flash(f"Booking marked {status.lower()}.", "success")
    return redirect(url_for("admin_dashboard"))

@app.post("/admin/notify-student")
@admin_required
def notify_student():
    student_email = request.form.get("student_email", "").strip().lower()
    reason = request.form.get("reason", "").strip()
    new_schedule = request.form.get("new_schedule", "").strip()
    if not student_email or not reason:
        flash("Student email and an explanation are required.", "error")
        return redirect(url_for("admin_dashboard"))
    connection = db()
    student = connection.execute("SELECT id,name FROM users WHERE email=?", (student_email,)).fetchone()
    if student:
        new_status = "Rescheduled" if new_schedule else "Cancelled"
        connection.execute("UPDATE bookings SET status=? WHERE user_id=? AND status='Pending'", (new_status, student["id"]))
        connection.commit()
    connection.close()
    if not student:
        flash("No student account was found for that email.", "error")
        return redirect(url_for("admin_dashboard"))
    schedule_text = f"\nSuggested new meeting schedule: {new_schedule}\n" if new_schedule else ""
    try:
        send_student_notice(student_email, "Update to your counseling appointment", f"Hello {student['name']},\n\nYour counseling appointment needs an update.\n\nReason from the administrator: {reason}{schedule_text}\nPlease reply to this email or submit a new appointment request if needed.\n\nACLC Student Counseling System")
        flash("The student was notified by email and pending bookings were cancelled.", "success")
    except Exception:
        flash("The booking was updated, but the SMTP email could not be sent. Check /smtp/health.", "warning")
    return redirect(url_for("admin_dashboard"))

@app.get("/smtp/health")
def smtp_health():
    """Check the SMTP SSL handshake without sending an email or exposing credentials."""
    try:
        email, password = load_smtp_credentials()
        context = ssl.create_default_context()
        with smtplib.SMTP_SSL("smtp.gmail.com", 465, context=context, timeout=10) as smtp:
            smtp.ehlo()
            smtp.login(email, password)
        return {"ok": True, "message": "SMTP SSL handshake and authentication succeeded."}
    except Exception as error:
        app.logger.warning("SMTP health check failed: %s", error)
        return {"ok": False, "message": "SMTP handshake failed. Check SMTP_EMAIL, SMTP_APP_PASSWORD, port 465, and app-password settings."}, 503

@app.post("/booking/<int:booking_id>/cancel")
@login_required
def cancel_booking(booking_id):
    connection = db()
    connection.execute("UPDATE bookings SET status='Cancelled' WHERE id=? AND user_id=? AND status != 'Cancelled'", (booking_id, session["user_id"]))
    connection.commit()
    connection.close()
    flash("Appointment cancelled.", "success")
    return redirect(url_for("history"))

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

if __name__ == "__main__":
    app.run(debug=True)
