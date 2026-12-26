"""Create repeatable demo accounts and student appointments for local testing."""
from datetime import date, timedelta
from database import initialize_database
from password_security import hash_password

DEMO_ACCOUNTS = [
    ("System Administrator", "ADMIN-001", "admin@aclcbukidnon.com", "Admin@123", "Admin", ""),
    ("BSIT Sample Student", "02-00-0001", "it.student@aclcbukidnon.com", "Student@123", "Student", "BSIT"),
    ("BSBA Sample Student", "02-00-0002", "bsba.student@aclcbukidnon.com", "Student@123", "Student", "BSBA"),
    ("Sample Staff Member", "STAFF-001", "staff1@aclcbukidnon.com", "Staff@123", "Staff", "Staff"),
]

connection = initialize_database()
for name, student_id, email, password, account_type, course in DEMO_ACCOUNTS:
    connection.execute("""INSERT INTO users (name,id_number,email,password,account_type)
        VALUES (?,?,?,?,?) ON CONFLICT(email) DO UPDATE SET
        name=excluded.name, id_number=excluded.id_number,
        password=excluded.password, account_type=excluded.account_type""",
        (name, student_id, email, hash_password(password), account_type))
    if account_type == "Student":
        connection.execute("UPDATE users SET course=? WHERE email=?", (course, email))

student_id = connection.execute("SELECT id FROM users WHERE email=?", (DEMO_ACCOUNTS[1][2],)).fetchone()[0]
has_booking = connection.execute("SELECT 1 FROM bookings WHERE user_id=? AND reason=?", (student_id, "Academic Concerns")).fetchone()
if not has_booking:
    appointment_date = (date.today() + timedelta(days=7)).isoformat()
    connection.execute("""INSERT INTO bookings
        (user_id,name,age,gender,course,year_level,section,date,time,place,reason,status)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
        (student_id, "Sample Student", 20, "Prefer not to say", "BSIT", "2", "2A",
         appointment_date, "09:00 AM", "Counseling Office", "Academic Concerns", "Pending"))

bsba_student_id = connection.execute(
    "SELECT id FROM users WHERE email=?", (DEMO_ACCOUNTS[2][2],)
).fetchone()[0]
has_bsba_booking = connection.execute(
    "SELECT 1 FROM bookings WHERE user_id=? AND reason=?",
    (bsba_student_id, "Career Guidance"),
).fetchone()
if not has_bsba_booking:
    appointment_date = (date.today() + timedelta(days=10)).isoformat()
    connection.execute("""INSERT INTO bookings
        (user_id,name,age,gender,course,year_level,section,date,time,place,reason,status)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
        (bsba_student_id, "BSBA Sample Student", 21, "Prefer not to say", "BSBA", "2", "2B",
         appointment_date, "10:00 AM", "Counseling Office", "Career Guidance", "Pending"))

connection.commit()
connection.close()
print("Demo data is ready.")
print("Admin:   admin@aclcbukidnon.com / Admin@123")
print("BSIT student: it.student@aclcbukidnon.com / Student@123")
print("BSBA student: bsba.student@aclcbukidnon.com / Student@123")
print("Staff:       staff1@aclcbukidnon.com / Staff@123")
