"""SQLite persistence for company preparation, isolated by AptiVerse user_id."""
from datetime import datetime

from database.database import get_connection


def initialize_company_tables():
    conn = get_connection()
    try:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS company_attempts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            company TEXT NOT NULL,
            category TEXT NOT NULL CHECK(category IN ('aptitude','technical')),
            question_id TEXT NOT NULL,
            topic TEXT NOT NULL,
            difficulty TEXT NOT NULL,
            student_answer TEXT,
            correct INTEGER NOT NULL CHECK(correct IN (0,1)),
            time_taken REAL NOT NULL DEFAULT 0,
            attempted_at TEXT NOT NULL,
            FOREIGN KEY(user_id) REFERENCES students(id) ON DELETE CASCADE
        );
        CREATE INDEX IF NOT EXISTS idx_company_attempt_user
            ON company_attempts(user_id, company, category);

        CREATE TABLE IF NOT EXISTS coding_attempts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            company TEXT NOT NULL,
            question_id TEXT NOT NULL,
            language TEXT NOT NULL,
            submitted_code TEXT NOT NULL,
            passed_test_cases INTEGER NOT NULL DEFAULT 0,
            total_test_cases INTEGER NOT NULL DEFAULT 0,
            status TEXT NOT NULL,
            submitted_at TEXT NOT NULL,
            FOREIGN KEY(user_id) REFERENCES students(id) ON DELETE CASCADE
        );
        CREATE INDEX IF NOT EXISTS idx_company_coding_user
            ON coding_attempts(user_id, company);

        CREATE TABLE IF NOT EXISTS company_mock_tests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            company TEXT NOT NULL,
            total_questions INTEGER NOT NULL,
            correct_answers INTEGER NOT NULL,
            score REAL NOT NULL,
            time_taken REAL NOT NULL,
            completed_at TEXT NOT NULL,
            FOREIGN KEY(user_id) REFERENCES students(id) ON DELETE CASCADE
        );
        CREATE INDEX IF NOT EXISTS idx_company_mock_user
            ON company_mock_tests(user_id, company);

        CREATE TABLE IF NOT EXISTS company_progress (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            company TEXT NOT NULL,
            aptitude_attempts INTEGER NOT NULL DEFAULT 0,
            technical_attempts INTEGER NOT NULL DEFAULT 0,
            coding_attempts INTEGER NOT NULL DEFAULT 0,
            best_mock_score REAL NOT NULL DEFAULT 0,
            updated_at TEXT NOT NULL,
            UNIQUE(user_id, company),
            FOREIGN KEY(user_id) REFERENCES students(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS company_reward_claims (
            user_id INTEGER NOT NULL,
            reward_key TEXT NOT NULL,
            xp_awarded INTEGER NOT NULL,
            claimed_at TEXT NOT NULL,
            PRIMARY KEY(user_id, reward_key),
            FOREIGN KEY(user_id) REFERENCES students(id) ON DELETE CASCADE
        );
        """)
        conn.commit()
    finally:
        conn.close()


def _touch_progress(conn, user_id, company):
    conn.execute("""
        INSERT INTO company_progress(user_id, company, updated_at)
        VALUES (?, ?, ?)
        ON CONFLICT(user_id, company) DO UPDATE SET updated_at = excluded.updated_at
    """, (user_id, company, datetime.now().isoformat()))
    counts = conn.execute("""
        SELECT
          (SELECT COUNT(*) FROM company_attempts WHERE user_id=? AND company=? AND category='aptitude'),
          (SELECT COUNT(*) FROM company_attempts WHERE user_id=? AND company=? AND category='technical'),
          (SELECT COUNT(*) FROM coding_attempts WHERE user_id=? AND company=?),
          (SELECT COALESCE(MAX(score),0) FROM company_mock_tests WHERE user_id=? AND company=?)
    """, (user_id, company, user_id, company, user_id, company, user_id, company)).fetchone()
    conn.execute("""
        UPDATE company_progress SET aptitude_attempts=?, technical_attempts=?,
          coding_attempts=?, best_mock_score=?, updated_at=? WHERE user_id=? AND company=?
    """, (*counts, datetime.now().isoformat(), user_id, company))


def save_mcq_attempt(user_id, company, question, answer, elapsed):
    correct = str(answer or "").strip().casefold() == str(question["correct_answer"]).strip().casefold()
    conn = get_connection()
    try:
        conn.execute("""
            INSERT INTO company_attempts
            (user_id, company, category, question_id, topic, difficulty,
             student_answer, correct, time_taken, attempted_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (user_id, company, question["category"], question["id"], question["topic"],
              question["difficulty"], answer, int(correct), max(0.0, float(elapsed)), datetime.now().isoformat()))
        _touch_progress(conn, user_id, company)
        conn.commit()
        return correct
    finally:
        conn.close()


def save_coding_attempt(user_id, company, question_id, language, code,
                        passed_test_cases=0, total_test_cases=0,
                        status="Practice only - not executed"):
    conn = get_connection()
    try:
        conn.execute("""
            INSERT INTO coding_attempts
            (user_id, company, question_id, language, submitted_code,
             passed_test_cases, total_test_cases, status, submitted_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (user_id, company, question_id, language, code,
              int(passed_test_cases), int(total_test_cases), str(status), datetime.now().isoformat()))
        _touch_progress(conn, user_id, company)
        conn.commit()
    finally:
        conn.close()


def save_mock_result(user_id, company, total, correct, elapsed):
    score = round((correct / total) * 100, 1) if total else 0.0
    conn = get_connection()
    try:
        conn.execute("""
            INSERT INTO company_mock_tests
            (user_id, company, total_questions, correct_answers, score, time_taken, completed_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (user_id, company, total, correct, score, max(0.0, float(elapsed)), datetime.now().isoformat()))
        _touch_progress(conn, user_id, company)
        conn.commit()
        return score
    finally:
        conn.close()


def get_company_progress(user_id, company):
    conn = get_connection()
    try:
        rows = conn.execute("""
            SELECT category, COUNT(*), COALESCE(SUM(correct), 0)
            FROM company_attempts WHERE user_id = ? AND company = ? GROUP BY category
        """, (user_id, company)).fetchall()
        by_category = {name: {"attempts": count, "correct": correct} for name, count, correct in rows}
        coding_count = conn.execute(
            "SELECT COUNT(*) FROM coding_attempts WHERE user_id = ? AND company = ?", (user_id, company)
        ).fetchone()[0]
        best_mock = conn.execute(
            "SELECT COALESCE(MAX(score), 0) FROM company_mock_tests WHERE user_id = ? AND company = ?", (user_id, company)
        ).fetchone()[0]
        total, correct = conn.execute(
            "SELECT COUNT(*), COALESCE(SUM(correct),0) FROM company_attempts WHERE user_id=? AND company=?",
            (user_id, company),
        ).fetchone()
        return {
            "aptitude": by_category.get("aptitude", {"attempts": 0, "correct": 0}),
            "technical": by_category.get("technical", {"attempts": 0, "correct": 0}),
            "coding_attempts": coding_count,
            "best_mock_score": float(best_mock or 0),
            "total_attempts": total,
            "total_correct": correct,
            "accuracy": round(100 * correct / total, 1) if total else 0.0,
        }
    finally:
        conn.close()


def get_company_analytics(user_id, company):
    conn = get_connection()
    try:
        topics = conn.execute("""
            SELECT topic, COUNT(*), COALESCE(SUM(correct),0)
            FROM company_attempts WHERE user_id=? AND company=?
            GROUP BY topic ORDER BY (1.0 * SUM(correct) / COUNT(*)) DESC
        """, (user_id, company)).fetchall()
        mocks = conn.execute("""
            SELECT total_questions, correct_answers, score, time_taken, completed_at
            FROM company_mock_tests WHERE user_id=? AND company=? ORDER BY id DESC LIMIT 10
        """, (user_id, company)).fetchall()
        return {
            "strongest_topics": [{"topic": r[0], "attempts": r[1], "accuracy": round(100*r[2]/r[1], 1)} for r in topics[:3] if r[1]],
            "weakest_topics": [{"topic": r[0], "attempts": r[1], "accuracy": round(100*r[2]/r[1], 1)} for r in reversed(topics[-3:]) if r[1]],
            "mock_tests": [{"total": r[0], "correct": r[1], "score": r[2], "time_taken": r[3], "completed_at": r[4]} for r in mocks],
        }
    finally:
        conn.close()


def claim_company_xp(user_id, reward_key, points):
    """Award company XP once per reward key without changing adaptive quiz rules."""
    from database.gamification import calculate_level

    points = max(0, int(points))
    conn = get_connection()
    try:
        cursor = conn.execute("""
            INSERT OR IGNORE INTO company_reward_claims(user_id, reward_key, xp_awarded, claimed_at)
            VALUES (?, ?, ?, ?)
        """, (user_id, reward_key, points, datetime.now().isoformat()))
        if cursor.rowcount != 1:
            conn.rollback()
            return False
        conn.execute("INSERT OR IGNORE INTO student_gamification(user_id) VALUES (?)", (user_id,))
        current = conn.execute("SELECT xp FROM student_gamification WHERE user_id=?", (user_id,)).fetchone()
        new_xp = int(current[0] or 0) + points
        conn.execute("UPDATE student_gamification SET xp=?, level=? WHERE user_id=?",
                     (new_xp, calculate_level(new_xp), user_id))
        conn.commit()
        return True
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
