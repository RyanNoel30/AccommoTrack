
import sqlite3
from datetime import date, datetime, time

from zoneinfo import ZoneInfo

ATLANTA_TZ = ZoneInfo("America/New_York")


def local_today():
    return datetime.now(ATLANTA_TZ).date()


def local_now():
    return datetime.now(ATLANTA_TZ).replace(tzinfo=None)

import pandas as pd
import streamlit as st

from database import (
    initialize_database,
    get_connection,
    fetch_all,
    execute_query
)

st.set_page_config(
    page_title="AccommoTrack",
    page_icon="♿",
    layout="wide"
)

initialize_database()

REQUEST_STATUSES = [
    "Pending",
    "In Progress",
    "Follow-Up Required",
    "Completed"
]

APPOINTMENT_STATUSES = [
    "Scheduled",
    "Checked In",
    "Completed",
    "Cancelled"
]


def dataframe(query, params=()):
    rows = fetch_all(query, params)
    return pd.DataFrame([dict(row) for row in rows])


def display_table(df):
    if df.empty:
        st.info("No matching records found.")
    else:
        st.dataframe(
            df,
            use_container_width=True,
            hide_index=True
        )


def student_options():
    rows = fetch_all("""
        SELECT student_id, first_name, last_name
        FROM students
        ORDER BY last_name, first_name
    """)

    return {
        f"{r['first_name']} {r['last_name']} "
        f"(ID: {r['student_id']})": r["student_id"]
        for r in rows
    }


def request_options():
    rows = fetch_all("""
        SELECT r.request_id, s.first_name, s.last_name
        FROM accommodation_requests r
        JOIN students s
            ON r.student_id = s.student_id
        ORDER BY r.request_id DESC
    """)

    return {
        f"REQ-{r['request_id']:04d} | "
        f"{r['first_name']} {r['last_name']}": r["request_id"]
        for r in rows
    }


def status_report():
    return dataframe("""
        SELECT status AS Status, COUNT(*) AS Total
        FROM accommodation_requests
        GROUP BY status
        ORDER BY Total DESC
    """)


def upcoming_report():
    return dataframe("""
        SELECT
            a.appointment_id AS Appointment_ID,
            s.first_name || ' ' || s.last_name AS Student,
            a.course AS Course,
            a.appointment_date AS Date,
            a.appointment_time AS Time,
            a.status AS Status
        FROM appointments a
        JOIN accommodation_requests r
            ON a.request_id = r.request_id
        JOIN students s
            ON r.student_id = s.student_id
        WHERE a.appointment_date >= ?
            AND a.status = 'Scheduled'
        ORDER BY a.appointment_date, a.appointment_time
    """, (local_today().isoformat(),))


def follow_up_report():
    return dataframe("""
        SELECT
            r.request_id AS Request_ID,
            s.first_name || ' ' || s.last_name AS Student,
            r.status AS Status,
            r.follow_up_date AS Follow_Up_Date
        FROM accommodation_requests r
        JOIN students s
            ON r.student_id = s.student_id
        WHERE r.status != 'Completed'
            AND (
                r.follow_up_date <= ?
                OR r.status = 'Follow-Up Required'
            )
        ORDER BY r.follow_up_date
    """, (local_today().isoformat(),))


st.sidebar.title("AccommoTrack")
st.sidebar.caption("Disability Services")

page = st.sidebar.radio(
    "Navigation",
    [
        "Dashboard",
        "Students",
        "Accommodation Requests",
        "Administrative Follow-Up",
        "Testing Appointments",
        "RFID/NFC Check-In",
        "Reports"
    ]
)

st.sidebar.divider()
st.sidebar.info(
    "Academic prototype. All records are fictional."
)

st.sidebar.caption(
    "CCIS 493 | Clark Atlanta University"
)

st.title(page)
st.caption(
    "AccommoTrack — Accommodation Management System"
)

# --------------------------------------------------
# PAGE 1: DASHBOARD
# --------------------------------------------------

if page == "Dashboard":
    st.subheader("Administrative Overview")

    counts = {
        row["Status"]: row["Total"]
        for row in status_report().to_dict("records")
    }

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Total Requests", sum(counts.values()))
    c2.metric("Pending", counts.get("Pending", 0))
    c3.metric(
        "In Progress",
        counts.get("In Progress", 0)
    )
    c4.metric("Completed", counts.get("Completed", 0))

    st.divider()

    left, right = st.columns(2)

    with left:
        st.subheader("Requests by Status")
        report = status_report()

        if not report.empty:
            st.bar_chart(report.set_index("Status"))
        else:
            st.info("No requests available.")

    with right:
        st.subheader("Outstanding Follow-Up")
        followups = follow_up_report()
        st.metric("Attention Required", len(followups))
        display_table(followups)

    st.subheader("Upcoming Testing Appointments")
    display_table(upcoming_report())

# --------------------------------------------------
# PAGE 2: STUDENTS
# --------------------------------------------------

elif page == "Students":

    st.subheader("Register Fictional Student")

    with st.form("student_form"):
        c1, c2 = st.columns(2)

        first = c1.text_input("First Name")
        last = c2.text_input("Last Name")
        email = st.text_input("Fictional Email")
        card = st.text_input("Fictional NFC Card ID")

        submitted = st.form_submit_button("Add Student")

        if submitted:
            if not all(
                x.strip() for x in [first, last, email, card]
            ):
                st.error("All fields are required.")

            elif (
                not email.strip().lower().endswith("@example.com")
                or email.strip().count("@") != 1
                or not email.strip().split("@")[0]
            ):
                st.error(
                    "Use a fictional example.com email address."
                )

            elif not card.strip().upper().startswith("NFC-"):
                st.error("Card ID must begin with NFC-.")

            else:
                try:
                    student_id = execute_query("""
                        INSERT INTO students
                        (first_name, last_name, email, card_id)
                        VALUES (?, ?, ?, ?)
                    """, (
                        first.strip(),
                        last.strip(),
                        email.strip().lower(),
                        card.strip().upper()
                    ))

                    st.success(
                        f"Student {student_id} created successfully."
                    )

                except sqlite3.IntegrityError:
                    st.error(
                        "Email or card identifier already exists."
                    )

    st.divider()
    st.subheader("Student Directory")

    search = st.text_input("Search Student")
    term = f"%{search.strip()}%"

    display_table(dataframe("""
        SELECT student_id, first_name, last_name,
               email, card_id
        FROM students
        WHERE first_name LIKE ?
           OR last_name LIKE ?
           OR email LIKE ?
           OR card_id LIKE ?
        ORDER BY last_name, first_name
    """, (term, term, term, term)))

# --------------------------------------------------
# PAGE 3: ACCOMMODATION REQUESTS
# --------------------------------------------------

elif page == "Accommodation Requests":
    if st.session_state.pop("request_updated", False):
        st.success("Request and action history updated.")

    create_tab, manage_tab = st.tabs([
        "Create Request",
        "Search and Update"
    ])

    with create_tab:
        students = student_options()

        categories = {
            r["category_name"]: r["category_id"]
            for r in fetch_all("""
                SELECT category_id, category_name
                FROM accommodation_categories
                ORDER BY category_name
            """)
        }

        if not students or not categories:
            st.warning(
                "Student and category records are required."
            )
        else:
            with st.form("request_form"):
                student = st.selectbox(
                    "Student", list(students)
                )
                category = st.selectbox(
                    "Accommodation Category",
                    list(categories)
                )
                description = st.text_area(
                    "Administrative Description"
                )
                follow_up = st.date_input(
                    "Follow-Up Date",
                    value=local_today()
                )

                submitted = st.form_submit_button(
                    "Create Request"
                )

                if submitted:
                    if not description.strip():
                        st.error("Description is required.")
                    else:
                        with get_connection() as conn:
                            cursor = conn.execute("""
                                INSERT INTO accommodation_requests
                                (student_id, category_id,
                                 description, follow_up_date)
                                VALUES (?, ?, ?, ?)
                            """, (
                                students[student],
                                categories[category],
                                description.strip(),
                                follow_up.isoformat()
                            ))

                            request_id = cursor.lastrowid

                            conn.execute("""
                                INSERT INTO administrative_actions
                                (request_id, action_type, notes)
                                VALUES (?, ?, ?)
                            """, (
                                request_id,
                                "Request Created",
                                "Request added for tracking."
                            ))

                        st.success(
                            f"Request REQ-{request_id:04d} created."
                        )

    with manage_tab:
        search = st.text_input(
            "Search by Request ID or Student Name"
        )

        status_filter = st.selectbox(
            "Filter by Status",
            ["All"] + REQUEST_STATUSES
        )

        term = f"%{search.strip()}%"

        query = """
            SELECT
                r.request_id AS Request_ID,
                s.first_name || ' ' || s.last_name AS Student,
                c.category_name AS Category,
                r.status AS Status,
                r.description AS Description,
                r.created_at AS Created,
                r.updated_at AS Updated,
                r.follow_up_date AS Follow_Up
            FROM accommodation_requests r
            JOIN students s
                ON r.student_id = s.student_id
            JOIN accommodation_categories c
                ON r.category_id = c.category_id
            WHERE (
                printf('REQ-%04d', r.request_id) LIKE ?
                OR CAST(r.request_id AS TEXT) LIKE ?
                OR (s.first_name || ' ' || s.last_name) LIKE ?
            )
        """

        params = [term, term, term]

        if status_filter != "All":
            query += " AND r.status = ?"
            params.append(status_filter)

        query += " ORDER BY r.request_id DESC"

        display_table(dataframe(query, params))

        st.divider()
        st.subheader("Update Request Status")

        requests = request_options()

        if requests:
            with st.form("update_request"):
                selected = st.selectbox(
                    "Select Request", list(requests)
                )
                new_status = st.selectbox(
                    "New Status", REQUEST_STATUSES
                )
                next_date = st.date_input(
                    "Next Follow-Up Date"
                )
                notes = st.text_area("Update Notes")

                submitted = st.form_submit_button(
                    "Update Request"
                )

                if submitted:
                    if not notes.strip():
                        st.error("Update notes are required.")
                    else:
                        request_id = requests[selected]

                        with get_connection() as conn:
                            old_status = conn.execute("""
                                SELECT status
                                FROM accommodation_requests
                                WHERE request_id = ?
                            """, (request_id,)).fetchone()[0]

                            conn.execute("""
                                UPDATE accommodation_requests
                                SET status = ?,
                                    follow_up_date = ?,
                                    updated_at = CURRENT_TIMESTAMP
                                WHERE request_id = ?
                            """, (
                                new_status,
                                None if new_status == "Completed"
                                else next_date.isoformat(),
                                request_id
                            ))

                            conn.execute("""
                                INSERT INTO administrative_actions
                                (request_id, action_type, notes)
                                VALUES (?, ?, ?)
                            """, (
                                request_id,
                                "Status Update",
                                f"{old_status} to {new_status}: "
                                f"{notes.strip()}"
                            ))

                        st.session_state["request_updated"] = True
                        st.rerun()

# --------------------------------------------------
# PAGE 4: ADMINISTRATIVE FOLLOW-UP
# --------------------------------------------------

elif page == "Administrative Follow-Up":

    requests = request_options()

    if not requests:
        st.warning("No accommodation requests available.")
    else:
        selected = st.selectbox(
            "Select Request", list(requests)
        )

        request_id = requests[selected]

        with st.form("follow_up_form"):
            action_type = st.selectbox(
                "Action Type",
                [
                    "Email Contact",
                    "Phone Contact",
                    "Administrative Review",
                    "Testing Coordination",
                    "Other"
                ]
            )

            notes = st.text_area("Action Notes")

            submitted = st.form_submit_button(
                "Record Follow-Up"
            )

            if submitted:
                if not notes.strip():
                    st.error("Action notes are required.")
                else:
                    with get_connection() as conn:
                        conn.execute("""
                            INSERT INTO administrative_actions
                            (request_id, action_type, notes)
                            VALUES (?, ?, ?)
                        """, (
                            request_id,
                            action_type,
                            notes.strip()
                        ))

                        conn.execute("""
                            UPDATE accommodation_requests
                            SET updated_at = CURRENT_TIMESTAMP
                            WHERE request_id = ?
                        """, (request_id,))

                    st.success("Follow-up recorded successfully.")

        st.subheader("Administrative Action History")

        display_table(dataframe("""
            SELECT action_id, action_type, notes, action_date
            FROM administrative_actions
            WHERE request_id = ?
            ORDER BY action_date DESC, action_id DESC
        """, (request_id,)))

# --------------------------------------------------
# PAGE 5: TESTING APPOINTMENTS
# --------------------------------------------------

elif page == "Testing Appointments":

    schedule_tab, update_tab = st.tabs([
        "Schedule Appointment",
        "Manage Appointments"
    ])

    with schedule_tab:
        requests = request_options()

        if requests:
            with st.form("appointment_form"):
                request = st.selectbox(
                    "Accommodation Request",
                    list(requests)
                )
                course = st.text_input("Course")
                exam_date = st.date_input(
                    "Testing Date",
                    min_value=local_today()
                )
                exam_time = st.time_input(
                    "Testing Time",
                    value=time(9, 0)
                )

                submitted = st.form_submit_button(
                    "Schedule Appointment"
                )

                if submitted:
                    if not course.strip():
                        st.error("Course name is required.")

                    elif datetime.combine(
                        exam_date, exam_time
                    ) < local_now():
                        st.error(
                            "Appointment must be in the future."
                        )

                    else:
                        with get_connection() as conn:
                            conn.execute("BEGIN IMMEDIATE")

                            conflict = conn.execute("""
                                SELECT a.appointment_id
                                FROM appointments a
                                JOIN accommodation_requests r
                                    ON a.request_id = r.request_id
                                WHERE r.student_id = (
                                    SELECT student_id
                                    FROM accommodation_requests
                                    WHERE request_id = ?
                                )
                                AND a.appointment_date = ?
                                AND a.appointment_time = ?
                                AND a.status IN (
                                    'Scheduled', 'Checked In'
                                )
                            """, (
                                requests[request],
                                exam_date.isoformat(),
                                exam_time.strftime("%H:%M")
                            )).fetchone()

                            if conflict:
                                st.error(
                                    "Student already has an "
                                    "appointment at this time."
                                )
                            else:
                                cursor = conn.execute("""
                                    INSERT INTO appointments
                                    (request_id, course,
                                     appointment_date,
                                     appointment_time)
                                    VALUES (?, ?, ?, ?)
                                """, (
                                    requests[request],
                                    course.strip(),
                                    exam_date.isoformat(),
                                    exam_time.strftime("%H:%M")
                                ))

                                st.success(
                                    f"Appointment "
                                    f"{cursor.lastrowid} scheduled."
                                )

    with update_tab:
        appointments = fetch_all("""
            SELECT appointment_id, course,
                   appointment_date, status
            FROM appointments
            ORDER BY appointment_date
        """)

        options = {
            f"APT-{a['appointment_id']:04d} | "
            f"{a['course']} | {a['appointment_date']} "
            f"| {a['status']}": a["appointment_id"]
            for a in appointments
        }

        if options:
            with st.form("update_appointment"):
                selected = st.selectbox(
                    "Select Appointment", list(options)
                )

                new_status = st.selectbox(
                    "Appointment Status",
                    ["Scheduled", "Completed", "Cancelled"]
                )

                submitted = st.form_submit_button(
                    "Update Appointment"
                )

                if submitted:
                    with get_connection() as conn:
                        cursor = conn.execute("""
                            UPDATE appointments
                            SET status = ?,
                                checked_in_at = CASE
                                    WHEN ? = 'Scheduled' THEN NULL
                                    ELSE checked_in_at
                                END
                            WHERE appointment_id = ?
                        """, (
                            new_status,
                            new_status,
                            options[selected]
                        ))

                    st.success("Appointment status updated.")

        st.subheader("All Testing Appointments")

        display_table(dataframe("""
            SELECT
                a.appointment_id,
                s.first_name || ' ' || s.last_name AS Student,
                a.course,
                a.appointment_date,
                a.appointment_time,
                a.status,
                a.checked_in_at
            FROM appointments a
            JOIN accommodation_requests r
                ON a.request_id = r.request_id
            JOIN students s
                ON r.student_id = s.student_id
            ORDER BY a.appointment_date, a.appointment_time
        """))

# --------------------------------------------------
# PAGE 6: RFID/NFC CHECK-IN
# --------------------------------------------------

elif page == "RFID/NFC Check-In":
    if st.session_state.pop("checkin_success", False):
        st.success("Check-in recorded successfully.")

    st.info(
        "Enter a fictional card identifier to simulate "
        "an RFID/NFC scan. No physical card is required."
    )

    card_id = st.text_input(
        "Scan or Enter Card Identifier",
        placeholder="NFC-0001"
    ).strip().upper()

    if card_id:
        student = fetch_all("""
            SELECT student_id, first_name, last_name
            FROM students
            WHERE card_id = ?
        """, (card_id,))

        if not student:
            st.error("Unrecognized card identifier.")

        else:
            student = student[0]

            st.success(
                f"Student identified: "
                f"{student['first_name']} "
                f"{student['last_name']}"
            )

            appointments = dataframe("""
                SELECT
                    a.appointment_id,
                    a.course,
                    a.appointment_date,
                    a.appointment_time,
                    a.status,
                    a.checked_in_at
                FROM appointments a
                JOIN accommodation_requests r
                    ON a.request_id = r.request_id
                WHERE r.student_id = ?
                ORDER BY a.appointment_date
            """, (student["student_id"],))

            display_table(appointments)

            eligible = fetch_all("""
                SELECT a.appointment_id, a.course
                FROM appointments a
                JOIN accommodation_requests r
                    ON a.request_id = r.request_id
                WHERE r.student_id = ?
                    AND a.appointment_date = ?
                    AND a.status = 'Scheduled'
            """, (
                student["student_id"],
                local_today().isoformat()
            ))

            if eligible:
                options = {
                    f"APT-{r['appointment_id']:04d} | "
                    f"{r['course']}": r["appointment_id"]
                    for r in eligible
                }

                selected = st.selectbox(
                    "Today's Appointment", list(options)
                )

                if st.button("Confirm Testing Check-In"):
                    with get_connection() as conn:
                        cursor = conn.execute("""
                            UPDATE appointments
                            SET status = 'Checked In',
                                checked_in_at = CURRENT_TIMESTAMP
                            WHERE appointment_id = ?
                                AND status = 'Scheduled'
                                AND appointment_date = ?
                        """, (
                            options[selected],
                            local_today().isoformat()
                        ))

                        updated = cursor.rowcount

                    if updated == 1:
                        st.session_state["checkin_success"] = True
                        st.rerun()

                    else:
                        st.error(
                            "Appointment is no longer eligible."
                        )
            else:
                st.warning(
                    "No scheduled appointments eligible "
                    "for check-in today."
                )

# --------------------------------------------------
# PAGE 7: REPORTS
# --------------------------------------------------

elif page == "Reports":

    report_type = st.selectbox(
        "Select Report",
        [
            "Requests by Status",
            "Upcoming Testing Appointments",
            "Outstanding Follow-Up"
        ]
    )

    if report_type == "Requests by Status":
        report = status_report()

        if not report.empty:
            st.bar_chart(report.set_index("Status"))

    elif report_type == "Upcoming Testing Appointments":
        report = upcoming_report()

    else:
        report = follow_up_report()

    st.subheader(report_type)
    st.metric("Report Rows", len(report))

    display_table(report)

    st.download_button(
        "Download Report as CSV",
        data=report.to_csv(index=False),
        file_name=(
            report_type.lower().replace(" ", "_") + ".csv"
        ),
        mime="text/csv"
    )

st.divider()
st.caption(
    "AccommoTrack | Academic Prototype | "
    "Fictional Data Only"
)
