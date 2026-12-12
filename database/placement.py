"""SQLite persistence for timed AptiVerse placement tests."""

import json
import time

from database.database import get_connection


def initialize_placement_tables():
    conn = get_connection()
    try:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS placement_test_attempts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                status TEXT NOT NULL DEFAULT 'active'
                    CHECK(status IN ('active', 'submitted')),
                started_at REAL NOT NULL,
                submitted_at REAL,
                score INTEGER,
                total_questions INTEGER NOT NULL,
                questions_json TEXT NOT NULL,
                answers_json TEXT NOT NULL DEFAULT '{}',
                test_number INTEGER NOT NULL DEFAULT 1,
                FOREIGN KEY (user_id) REFERENCES students(id) ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS idx_placement_user_attempts
            ON placement_test_attempts(user_id, id DESC);

            CREATE UNIQUE INDEX IF NOT EXISTS idx_placement_one_active_per_user
            ON placement_test_attempts(user_id) WHERE status = 'active';
        """)
        columns = {
            row[1] for row in conn.execute(
                "PRAGMA table_info(placement_test_attempts)"
            ).fetchall()
        }
        if "test_number" not in columns:
            conn.execute(
                "ALTER TABLE placement_test_attempts "
                "ADD COLUMN test_number INTEGER NOT NULL DEFAULT 1"
            )
        conn.commit()
    finally:
        conn.close()


def _decode_attempt(row):
    if row is None:
        return None
    return {
        "id": row[0],
        "user_id": row[1],
        "status": row[2],
        "started_at": row[3],
        "submitted_at": row[4],
        "score": row[5],
        "total_questions": row[6],
        "questions": json.loads(row[7]),
        "answers": json.loads(row[8] or "{}"),
        "test_number": row[9] if len(row) > 9 else 1,
    }


_ATTEMPT_SELECT = """
    SELECT id, user_id, status, started_at, submitted_at, score,
           total_questions, questions_json, answers_json, test_number
    FROM placement_test_attempts
"""


def get_active_placement_attempt(user_id, test_number=None):
    conn = get_connection()
    try:
        query = _ATTEMPT_SELECT + " WHERE user_id = ? AND status = 'active'"
        params = [user_id]
        if test_number is not None:
            query += " AND test_number = ?"
            params.append(int(test_number))
        query += " ORDER BY id DESC LIMIT 1"
        row = conn.execute(
            query,
            params,
        ).fetchone()
        return _decode_attempt(row)
    finally:
        conn.close()


def get_latest_placement_attempt(user_id, test_number=None):
    conn = get_connection()
    try:
        query = _ATTEMPT_SELECT + " WHERE user_id = ? AND status = 'submitted'"
        params = [user_id]
        if test_number is not None:
            query += " AND test_number = ?"
            params.append(int(test_number))
        query += " ORDER BY id DESC LIMIT 1"
        row = conn.execute(
            query,
            params,
        ).fetchone()
        return _decode_attempt(row)
    finally:
        conn.close()


def create_placement_attempt(user_id, questions, test_number=1):
    test_number = int(test_number)
    if test_number not in (1, 2):
        raise ValueError("Placement test number must be 1 or 2.")

    conn = get_connection()
    try:
        conn.execute("BEGIN IMMEDIATE")
        if test_number == 2:
            completed_test_one = conn.execute("""
                SELECT 1 FROM placement_test_attempts
                WHERE user_id = ? AND test_number = 1 AND status = 'submitted'
                LIMIT 1
            """, (user_id,)).fetchone()
            if not completed_test_one:
                conn.rollback()
                return None

        active = conn.execute(
            "SELECT id FROM placement_test_attempts WHERE user_id = ? AND status = 'active'",
            (user_id,),
        ).fetchone()
        if active:
            conn.commit()
            return active[0]

        cursor = conn.execute("""
            INSERT INTO placement_test_attempts
                (user_id, started_at, total_questions, questions_json,
                 answers_json, test_number)
            VALUES (?, ?, ?, ?, '{}', ?)
        """, (
            user_id,
            time.time(),
            len(questions),
            json.dumps(questions, ensure_ascii=False),
            test_number,
        ))
        conn.commit()
        return cursor.lastrowid
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def save_placement_answers(user_id, attempt_id, answers):
    conn = get_connection()
    try:
        cursor = conn.execute("""
            UPDATE placement_test_attempts
            SET answers_json = ?
            WHERE id = ? AND user_id = ? AND status = 'active'
        """, (json.dumps(answers, ensure_ascii=False), attempt_id, user_id))
        conn.commit()
        return cursor.rowcount == 1
    finally:
        conn.close()


def submit_placement_attempt(user_id, attempt_id):
    conn = get_connection()
    try:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute(
            _ATTEMPT_SELECT + " WHERE user_id = ? AND id = ?",
            (user_id, attempt_id),
        ).fetchone()
        attempt = _decode_attempt(row)
        if attempt is None:
            conn.rollback()
            return None
        if attempt["status"] == "submitted":
            conn.commit()
            return attempt

        score = sum(
            1 for question in attempt["questions"]
            if attempt["answers"].get(str(question["id"])) is not None
            and attempt["answers"][str(question["id"])].strip().casefold()
            == question["correct_answer"].strip().casefold()
        )
        submitted_at = time.time()
        conn.execute("""
            UPDATE placement_test_attempts
            SET status = 'submitted', score = ?, submitted_at = ?
            WHERE id = ? AND user_id = ? AND status = 'active'
        """, (score, submitted_at, attempt_id, user_id))
        conn.commit()
        attempt["status"] = "submitted"
        attempt["score"] = score
        attempt["submitted_at"] = submitted_at
        return attempt
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
