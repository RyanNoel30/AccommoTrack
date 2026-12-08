
import sqlite3
import tempfile
import unittest
from pathlib import Path

from database import initialize_database, get_connection


class TestAccommoTrack(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()

        self.db_path = (
            Path(self.temp_dir.name) / "test.db"
        )

        initialize_database(self.db_path)

        with get_connection(self.db_path) as conn:

            conn.execute("""
                INSERT INTO students
                (student_id, first_name, last_name,
                 email, card_id)
                VALUES (?, ?, ?, ?, ?)
            """, (
                1, "Test", "Student",
                "test@example.com", "NFC-TEST"
            ))

            conn.execute("""
                INSERT INTO accommodation_categories
                (category_id, category_name, description)
                VALUES (?, ?, ?)
            """, (
                1, "Extended Testing Time",
                "Fictional test category"
            ))

            conn.execute("""
                INSERT INTO accommodation_requests
                (request_id, student_id, category_id,
                 description, status, follow_up_date)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                1, 1, 1,
                "Fictional test request",
                "Pending", "2026-12-10"
            ))

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_01_database_tables(self):
        with get_connection(self.db_path) as conn:
            tables = conn.execute("""
                SELECT name
                FROM sqlite_master
                WHERE type = 'table'
                AND name NOT LIKE 'sqlite_%'
            """).fetchall()

        self.assertEqual(len(tables), 5)

    def test_02_create_student(self):
        with get_connection(self.db_path) as conn:
            conn.execute("""
                INSERT INTO students
                (first_name, last_name, email, card_id)
                VALUES (?, ?, ?, ?)
            """, (
                "Alex", "Example",
                "alex@example.com", "NFC-NEW"
            ))

            count = conn.execute("""
                SELECT COUNT(*) FROM students
            """).fetchone()[0]

        self.assertEqual(count, 2)

    def test_03_duplicate_email(self):
        with self.assertRaises(sqlite3.IntegrityError):
            with get_connection(self.db_path) as conn:
                conn.execute("""
                    INSERT INTO students
                    (first_name, last_name, email, card_id)
                    VALUES (?, ?, ?, ?)
                """, (
                    "Duplicate", "Student",
                    "test@example.com", "NFC-OTHER"
                ))

    def test_04_duplicate_card(self):
        with self.assertRaises(sqlite3.IntegrityError):
            with get_connection(self.db_path) as conn:
                conn.execute("""
                    INSERT INTO students
                    (first_name, last_name, email, card_id)
                    VALUES (?, ?, ?, ?)
                """, (
                    "Duplicate", "Card",
                    "other@example.com", "NFC-TEST"
                ))

    def test_05_create_request(self):
        with get_connection(self.db_path) as conn:
            cursor = conn.execute("""
                INSERT INTO accommodation_requests
                (student_id, category_id, description)
                VALUES (?, ?, ?)
            """, (1, 1, "Second fictional request"))

            request_id = cursor.lastrowid

            row = conn.execute("""
                SELECT status
                FROM accommodation_requests
                WHERE request_id = ?
            """, (request_id,)).fetchone()

        self.assertEqual(row["status"], "Pending")

    def test_06_invalid_foreign_key(self):
        with self.assertRaises(sqlite3.IntegrityError):
            with get_connection(self.db_path) as conn:
                conn.execute("""
                    INSERT INTO accommodation_requests
                    (student_id, category_id, description)
                    VALUES (?, ?, ?)
                """, (999, 1, "Invalid student"))

    def test_07_invalid_request_status(self):
        with self.assertRaises(sqlite3.IntegrityError):
            with get_connection(self.db_path) as conn:
                conn.execute("""
                    UPDATE accommodation_requests
                    SET status = ?
                    WHERE request_id = ?
                """, ("Invalid Status", 1))

    def test_08_update_request(self):
        with get_connection(self.db_path) as conn:
            conn.execute("""
                UPDATE accommodation_requests
                SET status = ?
                WHERE request_id = ?
            """, ("In Progress", 1))

        with get_connection(self.db_path) as conn:
            row = conn.execute("""
                SELECT status
                FROM accommodation_requests
                WHERE request_id = 1
            """).fetchone()

        self.assertEqual(row["status"], "In Progress")

    def test_09_administrative_action(self):
        with get_connection(self.db_path) as conn:
            conn.execute("""
                INSERT INTO administrative_actions
                (request_id, action_type, notes)
                VALUES (?, ?, ?)
            """, (
                1, "Email Contact",
                "Fictional follow-up completed"
            ))

            count = conn.execute("""
                SELECT COUNT(*)
                FROM administrative_actions
                WHERE request_id = 1
            """).fetchone()[0]

        self.assertEqual(count, 1)

    def test_10_schedule_appointment(self):
        with get_connection(self.db_path) as conn:
            conn.execute("""
                INSERT INTO appointments
                (request_id, course, appointment_date,
                 appointment_time)
                VALUES (?, ?, ?, ?)
            """, (
                1, "Cybersecurity",
                "2026-12-11", "10:00"
            ))

            row = conn.execute("""
                SELECT status FROM appointments
            """).fetchone()

        self.assertEqual(row["status"], "Scheduled")

    def test_11_valid_card_lookup(self):
        with get_connection(self.db_path) as conn:
            row = conn.execute("""
                SELECT student_id
                FROM students
                WHERE card_id = ?
            """, ("NFC-TEST",)).fetchone()

        self.assertEqual(row["student_id"], 1)

    def test_12_invalid_card_lookup(self):
        with get_connection(self.db_path) as conn:
            row = conn.execute("""
                SELECT student_id
                FROM students
                WHERE card_id = ?
            """, ("NFC-INVALID",)).fetchone()

        self.assertIsNone(row)

    def test_13_checkin_and_duplicate_prevention(self):
        with get_connection(self.db_path) as conn:
            conn.execute("""
                INSERT INTO appointments
                (request_id, course, appointment_date,
                 appointment_time)
                VALUES (?, ?, ?, ?)
            """, (
                1, "Cybersecurity",
                "2026-12-11", "10:00"
            ))

            query = """
                UPDATE appointments
                SET status = 'Checked In',
                    checked_in_at = CURRENT_TIMESTAMP
                WHERE appointment_id = ?
                AND status = 'Scheduled'
                AND appointment_date = ?
            """

            first = conn.execute(
                query, (1, "2026-12-11")
            ).rowcount

            second = conn.execute(
                query, (1, "2026-12-11")
            ).rowcount

            row = conn.execute("""
                SELECT status, checked_in_at
                FROM appointments
                WHERE appointment_id = 1
            """).fetchone()

        self.assertEqual(first, 1)
        self.assertEqual(second, 0)
        self.assertEqual(row["status"], "Checked In")
        self.assertIsNotNone(row["checked_in_at"])

    def test_14_status_report(self):
        with get_connection(self.db_path) as conn:
            rows = conn.execute("""
                SELECT status, COUNT(*) AS total
                FROM accommodation_requests
                GROUP BY status
            """).fetchall()

        result = {
            row["status"]: row["total"]
            for row in rows
        }

        self.assertEqual(result, {"Pending": 1})

    def test_15_transaction_rollback(self):
        with self.assertRaises(sqlite3.IntegrityError):
            with get_connection(self.db_path) as conn:

                conn.execute("""
                    UPDATE accommodation_requests
                    SET status = 'Completed'
                    WHERE request_id = 1
                """)

                conn.execute("""
                    INSERT INTO administrative_actions
                    (request_id, action_type, notes)
                    VALUES (?, ?, ?)
                """, (999, "Invalid", "Invalid request"))

        with get_connection(self.db_path) as conn:
            row = conn.execute("""
                SELECT status
                FROM accommodation_requests
                WHERE request_id = 1
            """).fetchone()

        self.assertEqual(row["status"], "Pending")

    def test_16_database_integrity(self):
        with get_connection(self.db_path) as conn:
            integrity = conn.execute(
                "PRAGMA integrity_check"
            ).fetchone()[0]

            violations = conn.execute(
                "PRAGMA foreign_key_check"
            ).fetchall()

        self.assertEqual(integrity, "ok")
        self.assertEqual(violations, [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
