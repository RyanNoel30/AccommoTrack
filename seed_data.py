
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from database import initialize_database, get_connection


def seed_database():
    initialize_database()
    today = datetime.now(ZoneInfo("America/New_York")).date()

    students = [
        ("Alex", "Morgan"),
        ("Jordan", "Taylor"),
        ("Casey", "Williams"),
        ("Cameron", "Davis"),
        ("Avery", "Johnson"),
        ("Riley", "Brown"),
        ("Morgan", "Wilson"),
        ("Jamie", "Thomas"),
        ("Taylor", "Jackson"),
        ("Drew", "Harris")
    ]

    categories = [
        ("Extended Testing Time",
         "Additional time for examinations."),
        ("Reduced Distraction Environment",
         "Alternative testing environment."),
        ("Assistive Technology",
         "Access to approved assistive tools."),
        ("Accessible Course Materials",
         "Coordination of accessible materials."),
        ("Note-Taking Support",
         "Administrative coordination of support.")
    ]

    statuses = [
        "Pending",
        "In Progress",
        "Follow-Up Required",
        "Completed"
    ]

    courses = [
        "Computer Science",
        "Mathematics",
        "English",
        "Biology",
        "Psychology",
        "History",
        "Cybersecurity",
        "Statistics"
    ]

    with get_connection() as conn:
        existing = conn.execute(
            "SELECT COUNT(*) FROM students"
        ).fetchone()[0]

        if existing > 0:
            print("Database already contains student records.")
            print("Seeding skipped to prevent duplication.")
            return

        student_ids = []
        category_ids = []
        request_ids = []

        for i, (first, last) in enumerate(students, 1):
            cursor = conn.execute("""
                INSERT INTO students
                (first_name, last_name, email, card_id)
                VALUES (?, ?, ?, ?)
            """, (
                first,
                last,
                f"student{i:03d}@example.com",
                f"NFC-{i:04d}"
            ))
            student_ids.append(cursor.lastrowid)

        for name, description in categories:
            cursor = conn.execute("""
                INSERT INTO accommodation_categories
                (category_name, description)
                VALUES (?, ?)
            """, (name, description))
            category_ids.append(cursor.lastrowid)

        for i in range(15):
            status = statuses[i % 4]

            follow_up = (
                None if status == "Completed"
                else (today + timedelta(days=i % 7 - 3)).isoformat()
            )

            cursor = conn.execute("""
                INSERT INTO accommodation_requests
                (student_id, category_id, description,
                 status, follow_up_date)
                VALUES (?, ?, ?, ?, ?)
            """, (
                student_ids[i % 10],
                category_ids[i % 5],
                "Fictional administrative accommodation request.",
                status,
                follow_up
            ))

            request_id = cursor.lastrowid
            request_ids.append(request_id)

            conn.execute("""
                INSERT INTO administrative_actions
                (request_id, action_type, notes)
                VALUES (?, ?, ?)
            """, (
                request_id,
                "Initial Review",
                "Request entered for administrative tracking."
            ))

        for i in range(8):
            conn.execute("""
                INSERT INTO appointments
                (request_id, course, appointment_date,
                 appointment_time, status)
                VALUES (?, ?, ?, ?, ?)
            """, (
                request_ids[i],
                courses[i],
                (today + timedelta(days=i)).isoformat(),
                f"{9 + i % 5:02d}:00",
                "Scheduled"
            ))

    print("=" * 45)
    print("ACCOMMOTRACK SAMPLE DATA")
    print("=" * 45)
    print("[OK] 10 fictional students")
    print("[OK] 5 accommodation categories")
    print("[OK] 15 accommodation requests")
    print("[OK] 15 administrative actions")
    print("[OK] 8 testing appointments")
    print("[OK] 10 fictional NFC identifiers")
    print("Sample data inserted successfully.")


if __name__ == "__main__":
    seed_database()
