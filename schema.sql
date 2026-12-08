
PRAGMA foreign_keys = ON;

-- Table 1: Fictional student records
CREATE TABLE IF NOT EXISTS students (
    student_id INTEGER PRIMARY KEY AUTOINCREMENT,
    first_name TEXT NOT NULL,
    last_name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    card_id TEXT NOT NULL UNIQUE
);

-- Table 2: Accommodation categories
CREATE TABLE IF NOT EXISTS accommodation_categories (
    category_id INTEGER PRIMARY KEY AUTOINCREMENT,
    category_name TEXT NOT NULL UNIQUE,
    description TEXT
);

-- Table 3: Accommodation requests
CREATE TABLE IF NOT EXISTS accommodation_requests (
    request_id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL,
    category_id INTEGER NOT NULL,
    description TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'Pending'
        CHECK (status IN (
            'Pending',
            'In Progress',
            'Follow-Up Required',
            'Completed'
        )),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    follow_up_date TEXT,
    FOREIGN KEY (student_id)
        REFERENCES students(student_id),
    FOREIGN KEY (category_id)
        REFERENCES accommodation_categories(category_id)
);

-- Table 4: Administrative follow-up actions
CREATE TABLE IF NOT EXISTS administrative_actions (
    action_id INTEGER PRIMARY KEY AUTOINCREMENT,
    request_id INTEGER NOT NULL,
    action_type TEXT NOT NULL,
    notes TEXT NOT NULL,
    action_date TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (request_id)
        REFERENCES accommodation_requests(request_id)
);

-- Table 5: Testing appointments
CREATE TABLE IF NOT EXISTS appointments (
    appointment_id INTEGER PRIMARY KEY AUTOINCREMENT,
    request_id INTEGER NOT NULL,
    course TEXT NOT NULL,
    appointment_date TEXT NOT NULL,
    appointment_time TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'Scheduled'
        CHECK (status IN (
            'Scheduled',
            'Checked In',
            'Completed',
            'Cancelled'
        )),
    checked_in_at TEXT,
    FOREIGN KEY (request_id)
        REFERENCES accommodation_requests(request_id)
);

-- Indexes to improve searches and reporting
CREATE INDEX IF NOT EXISTS idx_request_status
ON accommodation_requests(status);

CREATE INDEX IF NOT EXISTS idx_request_student
ON accommodation_requests(student_id);

CREATE INDEX IF NOT EXISTS idx_follow_up_date
ON accommodation_requests(follow_up_date);

CREATE INDEX IF NOT EXISTS idx_appointment_date
ON appointments(appointment_date);

CREATE INDEX IF NOT EXISTS idx_action_request
ON administrative_actions(request_id);
