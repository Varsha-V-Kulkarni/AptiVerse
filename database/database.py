import sqlite3
import hashlib
import secrets
import json

from pathlib import Path
from datetime import datetime


# Database location
BASE_DIR = Path(__file__).parent
DB_PATH = BASE_DIR / "aptiverse.db"


# 1. Connect to database
def get_connection():

    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")

    return conn


# 2. Initialize database and create tables
def initialize_database():

    conn = get_connection()
    cursor = conn.cursor()

    # Students table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL COLLATE NOCASE UNIQUE,
            student_name TEXT,
            department TEXT,
            usn TEXT COLLATE NOCASE,
            password_hash TEXT NOT NULL,
            salt TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    """)

    # Extend existing student accounts without deleting their saved progress.
    cursor.execute("PRAGMA table_info(students)")
    existing_student_columns = {row[1] for row in cursor.fetchall()}
    for column in ("student_name", "department", "usn"):
        if column not in existing_student_columns:
            cursor.execute(f"ALTER TABLE students ADD COLUMN {column} TEXT")

    # Legacy username accounts keep working: their username also serves as
    # their migrated name and USN until they create a new profile.
    cursor.execute("""
        UPDATE students
        SET student_name = username
        WHERE student_name IS NULL OR TRIM(student_name) = ''
    """)
    cursor.execute("""
        UPDATE students
        SET usn = username
        WHERE usn IS NULL OR TRIM(usn) = ''
    """)
    cursor.execute("""
        CREATE UNIQUE INDEX IF NOT EXISTS idx_students_usn
        ON students(usn COLLATE NOCASE)
        WHERE usn IS NOT NULL AND TRIM(usn) != ''
    """)

    # Student attempts table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS attempts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            question_id INTEGER NOT NULL,
            topic TEXT NOT NULL,
            difficulty TEXT NOT NULL,
            student_answer TEXT,
            correct INTEGER NOT NULL,
            time_taken REAL NOT NULL,
            created_at TEXT NOT NULL,

            FOREIGN KEY (user_id)
            REFERENCES students(id)
            ON DELETE CASCADE
        )
    """)

    # ------------------------------------------
    # DATABASE MIGRATION
    # Add question details to existing attempts
    # ------------------------------------------

    cursor.execute("PRAGMA table_info(attempts)")

    existing_columns = {
        row[1] for row in cursor.fetchall()
    }

    new_columns = {
        "question_text": "TEXT",
        "options": "TEXT",
        "correct_answer": "TEXT",
        "explanation": "TEXT"
    }

    for column, data_type in new_columns.items():

        if column not in existing_columns:

            cursor.execute(
                f"ALTER TABLE attempts ADD COLUMN {column} {data_type}"
            )

    # Index for faster history lookup
    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_attempts_user_topic
        ON attempts(user_id, topic)
    """)

    # Gamification table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS student_gamification (
            user_id INTEGER PRIMARY KEY,
            xp INTEGER DEFAULT 0,
            level INTEGER DEFAULT 1,
            current_streak INTEGER DEFAULT 0,
            best_streak INTEGER DEFAULT 0,

            FOREIGN KEY (user_id)
            REFERENCES students(id)
            ON DELETE CASCADE
        )
    """)

    # Achievements table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS achievements (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            badge_name TEXT NOT NULL,
            unlocked_at TEXT NOT NULL,

            UNIQUE(user_id, badge_name),

            FOREIGN KEY (user_id)
            REFERENCES students(id)
            ON DELETE CASCADE
        )
    """)

    conn.commit()
    conn.close()

    print("AptiVerse database initialized successfully!")


# 3. Password hashing
def hash_password(password, salt):

    password_bytes = password.encode("utf-8")
    salt_bytes = bytes.fromhex(salt)

    return hashlib.pbkdf2_hmac(
        "sha256",
        password_bytes,
        salt_bytes,
        200000
    ).hex()


# 4. Register student
def register_student(username, password, student_name=None, department=None, usn=None):

    username = username.strip()
    is_new_profile = usn is not None
    student_name = (student_name or username).strip()
    department = (department or "").strip()
    usn = (usn or username).strip()

    if len(username) < 3:
        return False, "Username must have at least 3 characters."

    if not student_name:
        return False, "Student name is required."

    if is_new_profile and not department:
        return False, "Department is required."

    if is_new_profile and not usn:
        return False, "USN is required."

    if len(password) < 8:
        return False, "Password must have at least 8 characters."

    salt = secrets.token_hex(16)

    password_hash = hash_password(password, salt)

    conn = get_connection()

    try:

        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO students
            (username, student_name, department, usn,
             password_hash, salt, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            username,
            student_name,
            department or None,
            usn,
            password_hash,
            salt,
            datetime.now().isoformat()
        ))

        user_id = cursor.lastrowid

        conn.commit()

        return True, user_id

    except sqlite3.IntegrityError:

        return False, "That USN or username is already registered. Check it and try again."

    finally:
        conn.close()


# 5. Login student
def login_student(username, password, student_name=None, department=None, usn=None):

    lookup_usn = (usn or username).strip()

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id, password_hash, salt, student_name, department, usn
        FROM students
        WHERE usn = ? COLLATE NOCASE
    """, (lookup_usn,))

    student = cursor.fetchone()

    conn.close()

    if student is None:
        return False, "Account not found."

    user_id, stored_hash, salt, stored_name, stored_department, stored_usn = student

    if student_name and (stored_name or "").strip().casefold() != student_name.strip().casefold():
        return False, "Student details did not match. Check the name and USN."

    entered_department = (department or "").strip()
    saved_department = (stored_department or "").strip()
    if saved_department:
        if student_name is None or department is None:
            return False, "Enter your student name and department to sign in."
        if not entered_department or entered_department.casefold() != saved_department.casefold():
            return False, "Department did not match the student record."
    elif entered_department:
        return False, "This legacy account has no department on record. Leave Department blank to sign in."

    entered_hash = hash_password(password, salt)

    if secrets.compare_digest(stored_hash, entered_hash):
        return True, user_id

    return False, "Incorrect password."


# 6. Save complete student attempt
def save_attempt(
    user_id,
    question_id,
    topic,
    difficulty,
    student_answer,
    correct,
    time_taken,
    question_text=None,
    options=None,
    correct_answer=None,
    explanation=None
):

    conn = get_connection()

    try:

        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO attempts (
                user_id,
                question_id,
                topic,
                difficulty,
                student_answer,
                correct,
                time_taken,
                created_at,
                question_text,
                options,
                correct_answer,
                explanation
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            user_id,
            question_id,
            topic,
            difficulty,
            student_answer,
            int(correct),
            float(time_taken),
            datetime.now().isoformat(),
            question_text,
            json.dumps(options, ensure_ascii=False)
            if options is not None else None,
            correct_answer,
            explanation
        ))

        conn.commit()

    finally:
        conn.close()


# 7. Get student's topic performance
def get_topic_performance(user_id, topic):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            COUNT(*),
            COALESCE(SUM(correct), 0),
            COALESCE(AVG(time_taken), 0)
        FROM attempts
        WHERE user_id = ? AND topic = ?
    """, (user_id, topic))

    total, correct, avg_time = cursor.fetchone()

    conn.close()

    accuracy = (
        (correct / total) * 100 if total > 0 else 0
    )

    return {
        "total_attempts": total,
        "accuracy": round(accuracy, 2),
        "average_time": round(avg_time, 2)
    }


# 8. Get all attempts for one student
def get_student_attempts(user_id):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            question_id,
            topic,
            difficulty,
            student_answer,
            correct,
            time_taken,
            created_at,
            question_text,
            options,
            correct_answer,
            explanation
        FROM attempts
        WHERE user_id = ?
        ORDER BY id ASC
    """, (user_id,))

    rows = cursor.fetchall()

    conn.close()

    columns = [
        "question_id",
        "topic",
        "difficulty",
        "student_answer",
        "correct",
        "time_taken",
        "created_at",
        "question_text",
        "options",
        "correct_answer",
        "explanation"
    ]

    attempts = [
        dict(zip(columns, row))
        for row in rows
    ]

    # Convert saved JSON options back into Python lists/dictionaries
    for attempt in attempts:

        if attempt["options"]:

            try:
                attempt["options"] = json.loads(attempt["options"])

            except (json.JSONDecodeError, TypeError):
                attempt["options"] = []

        else:
            attempt["options"] = []

    return attempts


# 9. Get student profile details
def get_student_profile(user_id):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id, username, student_name, department, usn, created_at
        FROM students
        WHERE id = ?
    """, (user_id,))

    result = cursor.fetchone()

    conn.close()

    if result is None:
        return None

    return {
        "id": result[0],
        "username": result[1],
        "student_name": result[2] or result[1],
        "department": result[3] or "",
        "usn": result[4] or result[1],
        "created_at": result[5]
    }


def search_students(search_term):
    """Find students by partial department name or USN."""
    term = (search_term or "").strip()
    if not term:
        return []

    pattern = f"%{term}%"
    conn = get_connection()
    try:
        rows = conn.execute("""
            SELECT id, student_name, department, usn, created_at
            FROM students
            WHERE department LIKE ? COLLATE NOCASE
               OR usn LIKE ? COLLATE NOCASE
            ORDER BY department COLLATE NOCASE, student_name COLLATE NOCASE
            LIMIT 100
        """, (pattern, pattern)).fetchall()
        return [
            {
                "id": row[0],
                "student_name": row[1] or "",
                "department": row[2] or "",
                "usn": row[3] or "",
                "created_at": row[4],
            }
            for row in rows
        ]
    finally:
        conn.close()


# 10. Test database
if __name__ == "__main__":

    initialize_database()

    print("\nAPTIVERSE STUDENT ACCOUNTS")
    print("--------------------------")

    print("1. Register")
    print("2. Login")

    choice = input("Choose option: ")

    username = input("Enter username: ")
    password = input("Enter password: ")

    if choice == "1":

        success, result = register_student(
            username,
            password
        )

        if success:
            print("\nRegistration successful!")
            print("Your student ID:", result)

        else:
            print("\n", result)

    elif choice == "2":

        success, result = login_student(
            username,
            password
        )

        if success:
            print("\nLogin successful!")
            print("Welcome, student ID:", result)

        else:
            print("\n", result)

    else:
        print("Invalid option.")
