"""
Student Management System - Flask Backend & SQLite Database
Includes Student CRUD, Partial Search, Dashboard Analytics, and Daily Attendance Tracking.
"""

from datetime import date, datetime
import os
import re
import sqlite3
from flask import Flask, jsonify, render_template, request

app = Flask(__name__)

# Path to SQLite database file inside the project folder
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE_PATH = os.path.join(BASE_DIR, "database.db")

VALID_STATUSES = {"Active", "On Hold", "Graduated"}
VALID_GENDERS = {"Male", "Female", "Other"}
VALID_ATTENDANCE_STATUSES = {"Present", "Absent", "Late"}
EMAIL_REGEX = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]{2,}$")
DATE_REGEX = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def get_db_connection():
    """Open a SQLite connection with dictionary-like row access and foreign keys enabled."""
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_database():
    """Create database tables automatically when the application starts."""
    conn = get_db_connection()
    try:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS students (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id TEXT NOT NULL UNIQUE,
                full_name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                phone TEXT NOT NULL,
                gender TEXT NOT NULL,
                dob TEXT NOT NULL,
                department TEXT NOT NULL,
                course TEXT NOT NULL,
                year_of_study TEXT NOT NULL,
                status TEXT NOT NULL CHECK(status IN ('Active', 'On Hold', 'Graduated')),
                address TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT (datetime('now')),
                updated_at TEXT NOT NULL DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS attendance (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_db_id INTEGER NOT NULL,
                attendance_date TEXT NOT NULL,
                status TEXT NOT NULL CHECK(status IN ('Present', 'Absent', 'Late')),
                remarks TEXT NOT NULL DEFAULT '',
                marked_at TEXT NOT NULL DEFAULT (datetime('now')),
                FOREIGN KEY (student_db_id) REFERENCES students(id) ON DELETE CASCADE,
                UNIQUE(student_db_id, attendance_date)
            );

            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );
            """
        )
        conn.execute(
            "INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)",
            ("institution_name", "St. Xavier Institute of Technology"),
        )
        conn.execute(
            "INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)",
            ("academic_year", "2026-2027"),
        )
        conn.commit()
    finally:
        conn.close()


def validate_student_payload(payload):
    """Validate incoming student form data and return cleaned fields or an error message."""
    fields = [
        "student_id",
        "full_name",
        "email",
        "phone",
        "gender",
        "dob",
        "department",
        "course",
        "year_of_study",
        "status",
        "address",
    ]
    cleaned = {}
    for field in fields:
        value = payload.get(field, "")
        cleaned[field] = value.strip() if isinstance(value, str) else ""

    if any(not cleaned[field] for field in fields):
        return False, "Please fill in all required fields.", None

    if not EMAIL_REGEX.match(cleaned["email"]):
        return False, "Please enter a valid email address.", None

    if cleaned["gender"] not in VALID_GENDERS:
        return False, "Please select a valid gender.", None

    if cleaned["status"] not in VALID_STATUSES:
        return False, "Please select a valid student status.", None

    if not DATE_REGEX.match(cleaned["dob"]):
        return False, "Please enter a valid date of birth.", None

    digits_only = re.sub(r"\D", "", cleaned["phone"])
    if len(digits_only) < 7:
        return False, "Please enter a valid phone number.", None

    return True, None, cleaned


def generate_next_student_id(conn):
    """Generate the next sequential Student ID such as STU-2026-001."""
    current_year = datetime.now().year
    prefix = f"STU-{current_year}-"
    rows = conn.execute(
        "SELECT student_id FROM students WHERE student_id LIKE ?",
        (f"{prefix}%",),
    ).fetchall()

    max_num = 0
    for row in rows:
        suffix = row["student_id"][len(prefix):]
        if suffix.isdigit():
            max_num = max(max_num, int(suffix))

    return f"{prefix}{max_num + 1:03d}"


@app.route("/")
def home():
    """Render the main Student Management System web application."""
    return render_template("index.html")


@app.route("/api/dashboard", methods=["GET"])
def get_dashboard():
    """Return real-time student KPIs, charts data, and daily attendance summary."""
    requested_date = request.args.get("date", "").strip()
    if not DATE_REGEX.match(requested_date):
        requested_date = date.today().isoformat()

    conn = get_db_connection()
    try:
        counts = conn.execute(
            """
            SELECT
                COUNT(*) AS totalStudents,
                SUM(CASE WHEN status = 'Active' THEN 1 ELSE 0 END) AS activeStudents,
                SUM(CASE WHEN status = 'On Hold' THEN 1 ELSE 0 END) AS onHoldStudents,
                SUM(CASE WHEN status = 'Graduated' THEN 1 ELSE 0 END) AS graduatedStudents
            FROM students
            """
        ).fetchone()

        dept_rows = conn.execute(
            """
            SELECT department, COUNT(*) AS count
            FROM students
            GROUP BY department
            ORDER BY count DESC, department ASC
            """
        ).fetchall()

        year_rows = conn.execute(
            """
            SELECT year_of_study, COUNT(*) AS count
            FROM students
            GROUP BY year_of_study
            ORDER BY year_of_study ASC
            """
        ).fetchall()

        att_counts = conn.execute(
            """
            SELECT
                COUNT(*) AS totalMarked,
                SUM(CASE WHEN status = 'Present' THEN 1 ELSE 0 END) AS presentCount,
                SUM(CASE WHEN status = 'Absent' THEN 1 ELSE 0 END) AS absentCount,
                SUM(CASE WHEN status = 'Late' THEN 1 ELSE 0 END) AS lateCount
            FROM attendance
            WHERE attendance_date = ?
            """,
            (requested_date,),
        ).fetchone()

        recent_dates = conn.execute(
            """
            SELECT
                attendance_date,
                SUM(CASE WHEN status = 'Present' THEN 1 ELSE 0 END) AS present_count,
                SUM(CASE WHEN status = 'Absent' THEN 1 ELSE 0 END) AS absent_count,
                SUM(CASE WHEN status = 'Late' THEN 1 ELSE 0 END) AS late_count,
                COUNT(*) AS total_marked
            FROM attendance
            GROUP BY attendance_date
            ORDER BY attendance_date DESC
            LIMIT 7
            """
        ).fetchall()

        total_students = counts["totalStudents"] or 0
        total_marked = att_counts["totalMarked"] or 0
        present_count = att_counts["presentCount"] or 0
        absent_count = att_counts["absentCount"] or 0
        late_count = att_counts["lateCount"] or 0
        unmarked_count = max(0, total_students - total_marked)
        attendance_rate = (
            round(((present_count + late_count) / total_marked) * 100)
            if total_marked > 0
            else 0
        )

        return jsonify(
            {
                "stats": {
                    "totalStudents": total_students,
                    "activeStudents": counts["activeStudents"] or 0,
                    "onHoldStudents": counts["onHoldStudents"] or 0,
                    "graduatedStudents": counts["graduatedStudents"] or 0,
                },
                "departmentDistribution": [dict(r) for r in dept_rows],
                "yearDistribution": [dict(r) for r in year_rows],
                "attendanceSummary": {
                    "date": requested_date,
                    "totalEligible": total_students,
                    "totalMarked": total_marked,
                    "presentCount": present_count,
                    "absentCount": absent_count,
                    "lateCount": late_count,
                    "unmarkedCount": unmarked_count,
                    "attendanceRate": attendance_rate,
                    "recentDates": [dict(r) for r in recent_dates],
                },
            }
        )
    except Exception as exc:
        return jsonify({"error": f"Database error: {str(exc)}"}), 500
    finally:
        conn.close()


@app.route("/api/students/next-id", methods=["GET"])
def api_next_student_id():
    """Return the next auto-generated Student ID."""
    conn = get_db_connection()
    try:
        return jsonify({"student_id": generate_next_student_id(conn)})
    finally:
        conn.close()


@app.route("/api/students", methods=["GET"])
def list_students():
    """List students with optional partial search and department/status filtering."""
    q = request.args.get("q", "").strip()
    department = request.args.get("department", "").strip()
    status = request.args.get("status", "").strip()

    conditions = []
    params = []

    if q:
        pattern = f"%{q}%"
        conditions.append(
            "(student_id LIKE ? OR full_name LIKE ? OR email LIKE ? OR department LIKE ? OR course LIKE ?)"
        )
        params.extend([pattern, pattern, pattern, pattern, pattern])

    if department and department != "All":
        conditions.append("department = ?")
        params.append(department)

    if status and status != "All":
        conditions.append("status = ?")
        params.append(status)

    where_sql = f"WHERE {' AND '.join(conditions)}" if conditions else ""

    conn = get_db_connection()
    try:
        rows = conn.execute(
            f"SELECT * FROM students {where_sql} ORDER BY id DESC",
            tuple(params),
        ).fetchall()
        return jsonify({"students": [dict(r) for r in rows]})
    finally:
        conn.close()


@app.route("/api/students", methods=["POST"])
def create_student():
    """Create a new student record after validation and duplicate checks."""
    payload = request.get_json(silent=True) or {}
    is_valid, error_msg, data = validate_student_payload(payload)
    if not is_valid:
        return jsonify({"error": error_msg}), 400

    conn = get_db_connection()
    try:
        dup_id = conn.execute(
            "SELECT id FROM students WHERE LOWER(student_id) = LOWER(?)",
            (data["student_id"],),
        ).fetchone()
        if dup_id:
            return jsonify({"error": "Student ID already exists."}), 409

        dup_email = conn.execute(
            "SELECT id FROM students WHERE LOWER(email) = LOWER(?)",
            (data["email"],),
        ).fetchone()
        if dup_email:
            return jsonify({"error": "Email address already exists."}), 409

        cursor = conn.execute(
            """
            INSERT INTO students (
                student_id, full_name, email, phone, gender, dob,
                department, course, year_of_study, status, address
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                data["student_id"],
                data["full_name"],
                data["email"],
                data["phone"],
                data["gender"],
                data["dob"],
                data["department"],
                data["course"],
                data["year_of_study"],
                data["status"],
                data["address"],
            ),
        )
        conn.commit()
        created = conn.execute(
            "SELECT * FROM students WHERE id = ?",
            (cursor.lastrowid,),
        ).fetchone()
        return jsonify(
            {
                "message": "Student added successfully!",
                "student": dict(created),
            }
        ), 201
    except Exception as exc:
        conn.rollback()
        return jsonify({"error": f"Failed to add student: {str(exc)}"}), 500
    finally:
        conn.close()


@app.route("/api/students/<int:record_id>", methods=["PUT"])
def update_student(record_id):
    """Update an existing student record without creating duplicates."""
    payload = request.get_json(silent=True) or {}
    is_valid, error_msg, data = validate_student_payload(payload)
    if not is_valid:
        return jsonify({"error": error_msg}), 400

    conn = get_db_connection()
    try:
        existing = conn.execute(
            "SELECT id FROM students WHERE id = ?", (record_id,)
        ).fetchone()
        if not existing:
            return jsonify({"error": "Student record not found."}), 404

        dup_id = conn.execute(
            "SELECT id FROM students WHERE LOWER(student_id) = LOWER(?) AND id != ?",
            (data["student_id"], record_id),
        ).fetchone()
        if dup_id:
            return jsonify({"error": "Student ID already exists."}), 409

        dup_email = conn.execute(
            "SELECT id FROM students WHERE LOWER(email) = LOWER(?) AND id != ?",
            (data["email"], record_id),
        ).fetchone()
        if dup_email:
            return jsonify({"error": "Email address already exists."}), 409

        conn.execute(
            """
            UPDATE students
            SET student_id = ?, full_name = ?, email = ?, phone = ?, gender = ?,
                dob = ?, department = ?, course = ?, year_of_study = ?, status = ?,
                address = ?, updated_at = datetime('now')
            WHERE id = ?
            """,
            (
                data["student_id"],
                data["full_name"],
                data["email"],
                data["phone"],
                data["gender"],
                data["dob"],
                data["department"],
                data["course"],
                data["year_of_study"],
                data["status"],
                data["address"],
                record_id,
            ),
        )
        conn.commit()
        updated = conn.execute(
            "SELECT * FROM students WHERE id = ?", (record_id,)
        ).fetchone()
        return jsonify(
            {
                "message": "Student details updated successfully!",
                "student": dict(updated),
            }
        )
    except Exception as exc:
        conn.rollback()
        return jsonify({"error": f"Failed to update student: {str(exc)}"}), 500
    finally:
        conn.close()


@app.route("/api/students/<int:record_id>", methods=["DELETE"])
def delete_student(record_id):
    """Permanently delete a student record and cascade attendance entries."""
    conn = get_db_connection()
    try:
        existing = conn.execute(
            "SELECT id FROM students WHERE id = ?", (record_id,)
        ).fetchone()
        if not existing:
            return jsonify({"error": "Student record not found."}), 404

        conn.execute("DELETE FROM students WHERE id = ?", (record_id,))
        conn.commit()
        return jsonify({"message": "Student deleted successfully!"})
    except Exception as exc:
        conn.rollback()
        return jsonify({"error": f"Failed to delete student: {str(exc)}"}), 500
    finally:
        conn.close()


@app.route("/api/students/seed-sample", methods=["POST"])
def seed_sample_students():
    """Insert 5 sample students for testing and demonstration."""
    samples = [
        ("STU-2026-001", "Janani V", "janani.v@college.edu", "9876543210", "Female", "2005-04-12", "CSE", "Python", "2nd Year", "Active", "14 Anna Nagar, Chennai, Tamil Nadu"),
        ("STU-2026-002", "Arun Kumar", "arun.kumar@college.edu", "9876543211", "Male", "2005-07-19", "IT", "Java", "2nd Year", "Active", "28 Gandhi Road, Coimbatore, Tamil Nadu"),
        ("STU-2026-003", "Priya S", "priya.s@college.edu", "9876543212", "Female", "2004-11-03", "ECE", "Embedded Systems", "3rd Year", "Active", "42 Lake View Street, Madurai, Tamil Nadu"),
        ("STU-2026-004", "Rahul M", "rahul.m@college.edu", "9876543213", "Male", "2006-01-25", "CSE", "Web Development", "1st Year", "On Hold", "9 Park Avenue, Bengaluru, Karnataka"),
        ("STU-2026-005", "Divya R", "divya.r@college.edu", "9876543214", "Female", "2003-09-08", "AIML", "Machine Learning", "2nd Year", "Graduated", "71 Residency Lane, Hyderabad, Telangana"),
    ]

    conn = get_db_connection()
    try:
        inserted = 0
        for row in samples:
            exists = conn.execute(
                "SELECT id FROM students WHERE LOWER(student_id) = LOWER(?) OR LOWER(email) = LOWER(?)",
                (row[0], row[2]),
            ).fetchone()
            if not exists:
                conn.execute(
                    """
                    INSERT INTO students (
                        student_id, full_name, email, phone, gender, dob,
                        department, course, year_of_study, status, address
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    row,
                )
                inserted += 1
        conn.commit()
        msg = (
            f"{inserted} sample students added successfully!"
            if inserted > 0
            else "Sample students are already present in the database."
        )
        return jsonify({"message": msg, "insertedCount": inserted})
    except Exception as exc:
        conn.rollback()
        return jsonify({"error": f"Failed to seed sample data: {str(exc)}"}), 500
    finally:
        conn.close()


@app.route("/api/attendance", methods=["GET"])
def get_attendance():
    """Fetch student roster joined with daily attendance status for a selected date."""
    attendance_date = request.args.get("date", "").strip()
    if not DATE_REGEX.match(attendance_date):
        attendance_date = date.today().isoformat()

    department = request.args.get("department", "").strip()
    params = [attendance_date, attendance_date]
    dept_sql = ""
    if department and department != "All":
        dept_sql = "WHERE s.department = ?"
        params.append(department)

    conn = get_db_connection()
    try:
        rows = conn.execute(
            f"""
            SELECT
                s.id AS student_db_id,
                s.student_id,
                s.full_name,
                s.email,
                s.department,
                s.course,
                s.year_of_study,
                s.status AS student_status,
                ? AS attendance_date,
                a.status AS attendance_status,
                COALESCE(a.remarks, '') AS remarks,
                a.marked_at
            FROM students s
            LEFT JOIN attendance a
                ON a.student_db_id = s.id AND a.attendance_date = ?
            {dept_sql}
            ORDER BY s.student_id ASC
            """,
            tuple(params),
        ).fetchall()
        return jsonify({"date": attendance_date, "records": [dict(r) for r in rows]})
    finally:
        conn.close()


@app.route("/api/attendance", methods=["POST"])
def save_attendance():
    """Insert or update daily attendance records (Present, Absent, Late) in SQLite."""
    payload = request.get_json(silent=True) or {}
    attendance_date = str(payload.get("date", "")).strip()
    records = payload.get("records", [])

    if not DATE_REGEX.match(attendance_date):
        return jsonify({"error": "Please select a valid attendance date."}), 400

    if not isinstance(records, list) or len(records) == 0:
        return jsonify({"error": "No attendance entries provided to save."}), 400

    conn = get_db_connection()
    try:
        saved_count = 0
        for item in records:
            student_db_id = item.get("student_db_id")
            status = str(item.get("status", "")).strip()
            remarks = str(item.get("remarks", "")).strip()[:200]

            if not isinstance(student_db_id, int) or status not in VALID_ATTENDANCE_STATUSES:
                continue

            student_exists = conn.execute(
                "SELECT id FROM students WHERE id = ?", (student_db_id,)
            ).fetchone()
            if not student_exists:
                continue

            conn.execute(
                """
                INSERT INTO attendance (student_db_id, attendance_date, status, remarks, marked_at)
                VALUES (?, ?, ?, ?, datetime('now'))
                ON CONFLICT(student_db_id, attendance_date)
                DO UPDATE SET
                    status = excluded.status,
                    remarks = excluded.remarks,
                    marked_at = datetime('now')
                """,
                (student_db_id, attendance_date, status, remarks),
            )
            saved_count += 1

        conn.commit()
        return jsonify(
            {
                "message": f"Attendance saved for {saved_count} student(s)!",
                "savedCount": saved_count,
            }
        )
    except Exception as exc:
        conn.rollback()
        return jsonify({"error": f"Failed to save attendance: {str(exc)}"}), 500
    finally:
        conn.close()


@app.route("/api/attendance/history", methods=["GET"])
def get_attendance_history():
    """Return summarized attendance counts grouped by date."""
    conn = get_db_connection()
    try:
        rows = conn.execute(
            """
            SELECT
                attendance_date,
                SUM(CASE WHEN status = 'Present' THEN 1 ELSE 0 END) AS present_count,
                SUM(CASE WHEN status = 'Absent' THEN 1 ELSE 0 END) AS absent_count,
                SUM(CASE WHEN status = 'Late' THEN 1 ELSE 0 END) AS late_count,
                COUNT(*) AS total_marked
            FROM attendance
            GROUP BY attendance_date
            ORDER BY attendance_date DESC
            LIMIT 30
            """
        ).fetchall()
        return jsonify({"history": [dict(r) for r in rows]})
    finally:
        conn.close()


@app.route("/api/settings", methods=["GET", "PUT"])
def manage_settings():
    """Read or update persisted portal settings."""
    conn = get_db_connection()
    try:
        if request.method == "GET":
            rows = conn.execute("SELECT key, value FROM settings").fetchall()
            data = {r["key"]: r["value"] for r in rows}
            return jsonify(
                {
                    "institution_name": data.get(
                        "institution_name", "St. Xavier Institute of Technology"
                    ),
                    "academic_year": data.get("academic_year", "2026-2027"),
                }
            )

        payload = request.get_json(silent=True) or {}
        institution_name = str(payload.get("institution_name", "")).strip()
        academic_year = str(payload.get("academic_year", "")).strip()
        if not institution_name or not academic_year:
            return jsonify(
                {"error": "Institution name and academic year are required."}
            ), 400

        conn.execute(
            """
            INSERT INTO settings (key, value) VALUES (?, ?)
            ON CONFLICT(key) DO UPDATE SET value = excluded.value
            """,
            ("institution_name", institution_name),
        )
        conn.execute(
            """
            INSERT INTO settings (key, value) VALUES (?, ?)
            ON CONFLICT(key) DO UPDATE SET value = excluded.value
            """,
            ("academic_year", academic_year),
        )
        conn.commit()
        return jsonify(
            {
                "message": "Settings saved successfully!",
                "institution_name": institution_name,
                "academic_year": academic_year,
            }
        )
    finally:
        conn.close()


# Ensure SQLite tables exist whenever the app initializes
init_database()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001, debug=False)
