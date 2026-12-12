"""Persistence helpers for AptiVerse Arena activities."""

import random
import sqlite3
import json
from datetime import date, datetime, timedelta

from database.database import get_connection


DAILY_TOPICS = (
    "Probability",
    "Percentages",
    "Time and Work",
    "Logical Reasoning",
    "Verbal Ability",
    "Data Interpretation",
)

ARENA_REWARDS = {
    "theme_aurora": {
        "name": "Aurora Profile Theme", "category": "Profile Theme", "cost": 60,
        "description": "A flowing aurora palette for your profile.", "icon": "🌌",
    },
    "theme_nebula": {
        "name": "Nebula Profile Theme", "category": "Profile Theme", "cost": 75,
        "description": "A deep violet and starlight profile theme.", "icon": "🪐",
    },
    "theme_solar": {
        "name": "Solar Flare Profile Theme", "category": "Profile Theme", "cost": 85,
        "description": "A warm gold and ember glow inspired by a rising star.", "icon": "☀️",
    },
    "theme_ocean": {
        "name": "Ocean Depths Profile Theme", "category": "Profile Theme", "cost": 90,
        "description": "A calm teal and deep blue profile atmosphere.", "icon": "🌊",
    },
    "theme_sakura": {
        "name": "Sakura Bloom Profile Theme", "category": "Profile Theme", "cost": 100,
        "description": "A soft rose and plum palette with a spring glow.", "icon": "🌸",
    },
    "theme_ember": {
        "name": "Ember Glow Profile Theme", "category": "Profile Theme", "cost": 115,
        "description": "A vivid crimson and copper look for your profile.", "icon": "🔥",
    },
    "accessory_comet": {
        "name": "Comet Avatar Accessory", "category": "Avatar Accessory", "cost": 40,
        "description": "Add a bright comet accent to your avatar.", "icon": "☄️",
    },
    "accessory_crown": {
        "name": "Star Crown", "category": "Avatar Accessory", "cost": 90,
        "description": "A crown for your next perfect run.", "icon": "👑",
    },
    "frame_amethyst": {
        "name": "Amethyst Profile Frame", "category": "Profile Frame", "cost": 100,
        "description": "A polished purple frame around your profile.", "icon": "💜",
    },
    "frame_galactic": {
        "name": "Galactic Profile Frame", "category": "Profile Frame", "cost": 140,
        "description": "A premium frame inspired by the night sky.", "icon": "✨",
    },
}


def _credit_coins_in_transaction(conn, user_id, amount, reference_key, description):
    if amount <= 0:
        raise ValueError("Coin credit must be a positive amount.")
    conn.execute("""
        INSERT OR IGNORE INTO arena_coin_wallets (user_id, balance) VALUES (?, 0)
    """, (user_id,))
    inserted = conn.execute("""
        INSERT OR IGNORE INTO arena_coin_transactions
        (user_id, amount, reference_key, description, created_at)
        VALUES (?, ?, ?, ?, ?)
    """, (user_id, amount, reference_key, description, datetime.now().isoformat()))
    if inserted.rowcount != 1:
        return False
    conn.execute("""
        UPDATE arena_coin_wallets SET balance = balance + ? WHERE user_id = ?
    """, (amount, user_id))
    return True


def get_arena_coin_balance(user_id):
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT balance FROM arena_coin_wallets WHERE user_id = ?", (user_id,)
        ).fetchone()
        return row[0] if row else 0
    finally:
        conn.close()


def award_arena_coins(user_id, amount, reference_key, description):
    if type(amount) is not int or amount <= 0 or not isinstance(reference_key, str) or not reference_key.strip():
        return False
    conn = get_connection()
    try:
        conn.execute("BEGIN IMMEDIATE")
        awarded = _credit_coins_in_transaction(
            conn, user_id, amount, reference_key, description
        )
        conn.commit()
        return get_arena_coin_balance(user_id) if awarded else False
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def get_arena_inventory(user_id):
    conn = get_connection()
    try:
        rows = conn.execute("""
            SELECT reward_id, coin_cost, acquired_at FROM arena_reward_inventory
            WHERE user_id = ? ORDER BY acquired_at
        """, (user_id,)).fetchall()
        return {
            row[0]: {"coin_cost": row[1], "acquired_at": row[2]}
            for row in rows
        }
    finally:
        conn.close()


def get_active_profile_theme(user_id):
    """Return the equipped theme, or auto-equip a previously owned theme."""
    conn = get_connection()
    try:
        row = conn.execute("""
            SELECT e.reward_id
            FROM arena_equipped_rewards e
            JOIN arena_reward_inventory i
              ON i.user_id = e.user_id AND i.reward_id = e.reward_id
            WHERE e.user_id = ? AND e.category = 'Profile Theme'
        """, (user_id,)).fetchone()
        if row is None:
            theme_ids = [
                reward_id for reward_id, reward in ARENA_REWARDS.items()
                if reward["category"] == "Profile Theme"
            ]
            placeholders = ",".join("?" for _ in theme_ids)
            row = conn.execute(f"""
                SELECT reward_id FROM arena_reward_inventory
                WHERE user_id = ? AND reward_id IN ({placeholders})
                ORDER BY acquired_at DESC LIMIT 1
            """, (user_id, *theme_ids)).fetchone()
            if row is None:
                return None
            conn.execute("""
                INSERT OR IGNORE INTO arena_equipped_rewards
                (user_id, category, reward_id, equipped_at)
                VALUES (?, 'Profile Theme', ?, ?)
            """, (user_id, row[0], datetime.now().isoformat()))
            conn.commit()
        reward = ARENA_REWARDS.get(row[0])
        return {"id": row[0], **reward} if reward else None
    finally:
        conn.close()


def equip_profile_theme(user_id, reward_id):
    reward = ARENA_REWARDS.get(reward_id) if isinstance(reward_id, str) else None
    if reward is None or reward["category"] != "Profile Theme":
        return False
    conn = get_connection()
    try:
        conn.execute("BEGIN IMMEDIATE")
        owned = conn.execute("""
            SELECT 1 FROM arena_reward_inventory
            WHERE user_id = ? AND reward_id = ?
        """, (user_id, reward_id)).fetchone()
        if owned is None:
            conn.rollback()
            return False
        conn.execute("""
            INSERT INTO arena_equipped_rewards
            (user_id, category, reward_id, equipped_at)
            VALUES (?, 'Profile Theme', ?, ?)
            ON CONFLICT(user_id, category) DO UPDATE SET
                reward_id = excluded.reward_id,
                equipped_at = excluded.equipped_at
        """, (user_id, reward_id, datetime.now().isoformat()))
        conn.commit()
        return True
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def get_arena_coin_transactions(user_id, limit=20):
    conn = get_connection()
    try:
        rows = conn.execute("""
            SELECT amount, description, created_at
            FROM arena_coin_transactions WHERE user_id = ?
            ORDER BY id DESC LIMIT ?
        """, (user_id, max(1, min(int(limit), 100)))).fetchall()
        return [
            {"amount": row[0], "description": row[1], "created_at": row[2]}
            for row in rows
        ]
    finally:
        conn.close()


def purchase_arena_reward(user_id, reward_id):
    if not isinstance(reward_id, str):
        return {"success": False, "reason": "invalid_reward"}
    reward = ARENA_REWARDS.get(reward_id)
    if reward is None:
        return {"success": False, "reason": "invalid_reward"}
    conn = get_connection()
    try:
        conn.execute("BEGIN IMMEDIATE")
        owned = conn.execute("""
            SELECT 1 FROM arena_reward_inventory
            WHERE user_id = ? AND reward_id = ?
        """, (user_id, reward_id)).fetchone()
        if owned:
            conn.rollback()
            return {"success": False, "reason": "already_owned"}
        conn.execute("""
            INSERT OR IGNORE INTO arena_coin_wallets (user_id, balance) VALUES (?, 0)
        """, (user_id,))
        balance = conn.execute("""
            SELECT balance FROM arena_coin_wallets WHERE user_id = ?
        """, (user_id,)).fetchone()[0]
        if balance < reward["cost"]:
            conn.rollback()
            return {"success": False, "reason": "insufficient_funds", "balance": balance}

        reference = f"shop:{reward_id}"
        cursor = conn.execute("""
            INSERT OR IGNORE INTO arena_coin_transactions
            (user_id, amount, reference_key, description, created_at)
            VALUES (?, ?, ?, ?, ?)
        """, (
            user_id, -reward["cost"], reference,
            f"Purchased {reward['name']}", datetime.now().isoformat(),
        ))
        if cursor.rowcount != 1:
            conn.rollback()
            return {"success": False, "reason": "already_owned"}
        conn.execute("""
            UPDATE arena_coin_wallets SET balance = balance - ? WHERE user_id = ?
        """, (reward["cost"], user_id))
        conn.execute("""
            INSERT INTO arena_reward_inventory
            (user_id, reward_id, coin_cost, acquired_at)
            VALUES (?, ?, ?, ?)
        """, (user_id, reward_id, reward["cost"], datetime.now().isoformat()))
        if reward["category"] == "Profile Theme":
            conn.execute("""
                INSERT INTO arena_equipped_rewards
                (user_id, category, reward_id, equipped_at)
                VALUES (?, 'Profile Theme', ?, ?)
                ON CONFLICT(user_id, category) DO UPDATE SET
                    reward_id = excluded.reward_id,
                    equipped_at = excluded.equipped_at
            """, (user_id, reward_id, datetime.now().isoformat()))
        conn.commit()
        return {"success": True, "balance": balance - reward["cost"]}
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def initialize_arena_tables():
    """Create the daily challenge tables without changing existing tables."""
    conn = get_connection()
    try:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS arena_daily_answers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                challenge_date TEXT NOT NULL,
                question_position INTEGER NOT NULL,
                question_id INTEGER NOT NULL,
                student_answer TEXT NOT NULL,
                correct INTEGER NOT NULL,
                answered_at TEXT NOT NULL,
                UNIQUE(user_id, challenge_date, question_position),
                FOREIGN KEY (user_id) REFERENCES students(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS arena_daily_rewards (
                user_id INTEGER NOT NULL,
                challenge_date TEXT NOT NULL,
                xp_awarded INTEGER NOT NULL,
                coins_awarded INTEGER NOT NULL DEFAULT 0,
                claimed_at TEXT NOT NULL,
                PRIMARY KEY(user_id, challenge_date),
                FOREIGN KEY (user_id) REFERENCES students(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS arena_boss_runs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                topic TEXT NOT NULL,
                difficulty TEXT NOT NULL,
                question_ids TEXT NOT NULL,
                started_at REAL NOT NULL,
                deadline_at REAL NOT NULL,
                status TEXT NOT NULL DEFAULT 'active',
                score INTEGER,
                bonus_xp INTEGER NOT NULL DEFAULT 0,
                bonus_coins INTEGER NOT NULL DEFAULT 0,
                completed_at TEXT,
                FOREIGN KEY (user_id) REFERENCES students(id) ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS idx_arena_boss_user_status
            ON arena_boss_runs(user_id, status);

            CREATE TABLE IF NOT EXISTS arena_boss_answers (
                run_id INTEGER NOT NULL,
                question_position INTEGER NOT NULL,
                question_id INTEGER NOT NULL,
                student_answer TEXT NOT NULL,
                correct INTEGER NOT NULL,
                time_taken REAL NOT NULL DEFAULT 0,
                answered_at TEXT NOT NULL,
                PRIMARY KEY(run_id, question_position),
                FOREIGN KEY (run_id) REFERENCES arena_boss_runs(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS arena_quest_claims (
                user_id INTEGER NOT NULL,
                quest_id TEXT NOT NULL,
                period_type TEXT NOT NULL,
                period_start TEXT NOT NULL,
                xp_awarded INTEGER NOT NULL,
                coins_awarded INTEGER NOT NULL DEFAULT 0,
                claimed_at TEXT NOT NULL,
                PRIMARY KEY(user_id, quest_id, period_type, period_start),
                FOREIGN KEY (user_id) REFERENCES students(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS arena_tournament_runs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                tournament_id TEXT NOT NULL,
                period_start TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'active',
                started_at TEXT NOT NULL,
                UNIQUE(user_id, tournament_id),
                FOREIGN KEY (user_id) REFERENCES students(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS arena_tournament_answers (
                run_id INTEGER NOT NULL,
                question_position INTEGER NOT NULL,
                question_id INTEGER NOT NULL,
                student_answer TEXT NOT NULL,
                correct INTEGER NOT NULL,
                time_taken REAL NOT NULL DEFAULT 0,
                answered_at TEXT NOT NULL,
                PRIMARY KEY(run_id, question_position),
                FOREIGN KEY (run_id) REFERENCES arena_tournament_runs(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS arena_tournament_submissions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                run_id INTEGER NOT NULL UNIQUE,
                user_id INTEGER NOT NULL,
                tournament_id TEXT NOT NULL,
                period_start TEXT NOT NULL,
                score INTEGER NOT NULL,
                total_questions INTEGER NOT NULL,
                coins_awarded INTEGER NOT NULL DEFAULT 0,
                submitted_at TEXT NOT NULL,
                UNIQUE(user_id, tournament_id),
                FOREIGN KEY (run_id) REFERENCES arena_tournament_runs(id) ON DELETE CASCADE,
                FOREIGN KEY (user_id) REFERENCES students(id) ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS idx_arena_tournament_rank
            ON arena_tournament_submissions(tournament_id, score DESC, submitted_at ASC);

            CREATE TABLE IF NOT EXISTS arena_coin_wallets (
                user_id INTEGER PRIMARY KEY,
                balance INTEGER NOT NULL DEFAULT 0 CHECK(balance >= 0),
                FOREIGN KEY (user_id) REFERENCES students(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS arena_coin_transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                amount INTEGER NOT NULL,
                reference_key TEXT NOT NULL,
                description TEXT NOT NULL,
                created_at TEXT NOT NULL,
                UNIQUE(user_id, reference_key),
                FOREIGN KEY (user_id) REFERENCES students(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS arena_reward_inventory (
                user_id INTEGER NOT NULL,
                reward_id TEXT NOT NULL,
                coin_cost INTEGER NOT NULL,
                acquired_at TEXT NOT NULL,
                PRIMARY KEY(user_id, reward_id),
                FOREIGN KEY (user_id) REFERENCES students(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS arena_equipped_rewards (
                user_id INTEGER NOT NULL,
                category TEXT NOT NULL,
                reward_id TEXT NOT NULL,
                equipped_at TEXT NOT NULL,
                PRIMARY KEY(user_id, category),
                FOREIGN KEY (user_id, reward_id)
                    REFERENCES arena_reward_inventory(user_id, reward_id)
                    ON DELETE CASCADE
            );
        """)
        boss_answer_columns = {
            row[1] for row in conn.execute("PRAGMA table_info(arena_boss_answers)")
        }
        if "time_taken" not in boss_answer_columns:
            conn.execute(
                "ALTER TABLE arena_boss_answers ADD COLUMN time_taken REAL NOT NULL DEFAULT 0"
            )
        for table, column, declaration in (
            ("arena_daily_rewards", "coins_awarded", "INTEGER NOT NULL DEFAULT 0"),
            ("arena_boss_runs", "bonus_coins", "INTEGER NOT NULL DEFAULT 0"),
            ("arena_quest_claims", "coins_awarded", "INTEGER NOT NULL DEFAULT 0"),
            ("arena_tournament_submissions", "coins_awarded", "INTEGER NOT NULL DEFAULT 0"),
        ):
            columns = {row[1] for row in conn.execute(f"PRAGMA table_info({table})")}
            if column not in columns:
                conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {declaration}")
        conn.commit()
    finally:
        conn.close()


def get_daily_challenge_questions(challenge_day=None):
    """Return five stable questions for a date, spanning five distinct topics."""
    from question_bank.question_engine import load_questions

    challenge_day = challenge_day or date.today()
    questions = load_questions()
    rng = random.Random(challenge_day.toordinal())
    topics = list(DAILY_TOPICS)
    rng.shuffle(topics)

    selected = []
    for topic in topics[:5]:
        candidates = [q for q in questions if q["topic"] == topic]
        selected.append(rng.choice(candidates))
    return selected


def get_daily_progress(user_id, challenge_day=None):
    challenge_day = challenge_day or date.today()
    day_key = challenge_day.isoformat()
    conn = get_connection()
    try:
        rows = conn.execute("""
            SELECT question_position, question_id, student_answer, correct, answered_at
            FROM arena_daily_answers
            WHERE user_id = ? AND challenge_date = ?
            ORDER BY question_position
        """, (user_id, day_key)).fetchall()
        reward = conn.execute("""
            SELECT xp_awarded, coins_awarded FROM arena_daily_rewards
            WHERE user_id = ? AND challenge_date = ?
        """, (user_id, day_key)).fetchone()
        answers = {
            row[0]: {
                "question_id": row[1],
                "student_answer": row[2],
                "correct": bool(row[3]),
                "answered_at": row[4],
            }
            for row in rows
        }
        return {
            "answers": answers,
            "completed": len(answers) == 5,
            "reward_claimed": reward is not None,
            "bonus_xp": reward[0] if reward else 0,
            "bonus_coins": reward[1] if reward else 0,
        }
    finally:
        conn.close()


def save_daily_answer(user_id, challenge_day, position, question, answer, correct):
    """Save one response once; return False if that slot was already answered."""
    conn = get_connection()
    try:
        conn.execute("""
            INSERT INTO arena_daily_answers (
                user_id, challenge_date, question_position, question_id,
                student_answer, correct, answered_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            user_id,
            challenge_day.isoformat(),
            position,
            question["id"],
            answer,
            int(correct),
            datetime.now().isoformat(),
        ))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        conn.rollback()
        return False
    finally:
        conn.close()


def award_daily_completion_bonus(user_id, challenge_day=None, bonus_xp=50, bonus_coins=20):
    """Award the daily completion bonus at most once, without changing streaks."""
    from database.gamification import calculate_level

    challenge_day = challenge_day or date.today()
    day_key = challenge_day.isoformat()
    conn = get_connection()
    try:
        conn.execute("BEGIN IMMEDIATE")
        completed = conn.execute("""
            SELECT COUNT(*) FROM arena_daily_answers
            WHERE user_id = ? AND challenge_date = ?
        """, (user_id, day_key)).fetchone()[0]
        if completed != 5:
            conn.rollback()
            return False

        cursor = conn.execute("""
            INSERT OR IGNORE INTO arena_daily_rewards
            (user_id, challenge_date, xp_awarded, coins_awarded, claimed_at)
            VALUES (?, ?, ?, ?, ?)
        """, (user_id, day_key, bonus_xp, bonus_coins, datetime.now().isoformat()))
        if cursor.rowcount != 1:
            conn.rollback()
            return False

        conn.execute("""
            INSERT OR IGNORE INTO student_gamification (user_id)
            VALUES (?)
        """, (user_id,))
        current_xp = conn.execute("""
            SELECT xp FROM student_gamification WHERE user_id = ?
        """, (user_id,)).fetchone()[0]
        new_xp = current_xp + bonus_xp
        conn.execute("""
            UPDATE student_gamification SET xp = ?, level = ? WHERE user_id = ?
        """, (new_xp, calculate_level(new_xp), user_id))
        _credit_coins_in_transaction(
            conn, user_id, bonus_coins, f"daily-completion:{day_key}",
            "Completed all five Daily Challenge questions",
        )
        conn.commit()
        return True
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def get_active_boss_run(user_id):
    conn = get_connection()
    try:
        row = conn.execute("""
            SELECT id, topic, difficulty, question_ids, started_at, deadline_at
            FROM arena_boss_runs
            WHERE user_id = ? AND status = 'active'
            ORDER BY id DESC LIMIT 1
        """, (user_id,)).fetchone()
        if row is None:
            return None
        return {
            "id": row[0], "topic": row[1], "difficulty": row[2],
            "question_ids": json.loads(row[3]), "started_at": row[4],
            "deadline_at": row[5],
        }
    finally:
        conn.close()


def create_boss_run(user_id, topic, difficulty, question_ids, duration_seconds=300):
    now = datetime.now().timestamp()
    conn = get_connection()
    try:
        conn.execute("BEGIN IMMEDIATE")
        active = conn.execute("""
            SELECT id FROM arena_boss_runs
            WHERE user_id = ? AND status = 'active'
        """, (user_id,)).fetchone()
        if active:
            conn.rollback()
            return active[0]
        cursor = conn.execute("""
            INSERT INTO arena_boss_runs
            (user_id, topic, difficulty, question_ids, started_at, deadline_at)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            user_id, topic, difficulty, json.dumps(question_ids),
            now, now + duration_seconds,
        ))
        run_id = cursor.lastrowid
        conn.commit()
        return run_id
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def get_boss_answers(run_id):
    conn = get_connection()
    try:
        rows = conn.execute("""
            SELECT question_position, question_id, student_answer, correct, time_taken
            FROM arena_boss_answers WHERE run_id = ? ORDER BY question_position
        """, (run_id,)).fetchall()
        return {
            row[0]: {
                "question_id": row[1], "answer": row[2],
                "correct": bool(row[3]), "time_taken": row[4],
            }
            for row in rows
        }
    finally:
        conn.close()


def save_boss_answer(user_id, run_id, position, question, answer, correct, time_taken=0):
    conn = get_connection()
    try:
        conn.execute("BEGIN IMMEDIATE")
        run = conn.execute("""
            SELECT deadline_at FROM arena_boss_runs
            WHERE id = ? AND user_id = ? AND status = 'active'
        """, (run_id, user_id)).fetchone()
        if run is None or datetime.now().timestamp() >= run[0]:
            conn.rollback()
            return False
        existing = conn.execute("""
            SELECT 1 FROM arena_boss_answers
            WHERE run_id = ? AND question_position = ?
        """, (run_id, position)).fetchone()
        values = (
            question["id"], answer, int(correct), max(0.0, float(time_taken)),
            datetime.now().isoformat(), run_id, position,
        )
        if existing:
            conn.execute("""
                UPDATE arena_boss_answers
                SET question_id = ?, student_answer = ?, correct = ?,
                    time_taken = ?, answered_at = ?
                WHERE run_id = ? AND question_position = ?
            """, values)
        else:
            conn.execute("""
                INSERT INTO arena_boss_answers
                (question_id, student_answer, correct, time_taken, answered_at, run_id, question_position)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, values)
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        conn.rollback()
        return False
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def finish_boss_run(run_id, bonus_xp=100):
    """Finalize a run once; award the win bonus at 7/10 or better."""
    from database.gamification import calculate_level

    conn = get_connection()
    try:
        conn.execute("BEGIN IMMEDIATE")
        run = conn.execute("""
            SELECT user_id, deadline_at, status, score, bonus_xp, bonus_coins
            FROM arena_boss_runs WHERE id = ?
        """, (run_id,)).fetchone()
        if run is None:
            conn.rollback()
            return None
        user_id, deadline, status, saved_score, saved_bonus, saved_coins = run
        if status != "active":
            conn.rollback()
            return {
                "score": saved_score or 0, "bonus_xp": saved_bonus,
                "bonus_coins": saved_coins, "won": (saved_score or 0) >= 7,
                "newly_completed": False,
            }

        answer_count, score = conn.execute("""
            SELECT COUNT(*), COALESCE(SUM(correct), 0)
            FROM arena_boss_answers WHERE run_id = ?
        """, (run_id,)).fetchone()
        if answer_count < 10 and datetime.now().timestamp() < deadline:
            conn.rollback()
            return None

        won = score >= 7
        reward = bonus_xp if won else 0
        coin_reward = 50 if won else 0
        conn.execute("""
            UPDATE arena_boss_runs
            SET status = 'completed', score = ?, bonus_xp = ?, bonus_coins = ?, completed_at = ?
            WHERE id = ? AND status = 'active'
        """, (score, reward, coin_reward, datetime.now().isoformat(), run_id))
        if reward:
            conn.execute("""
                INSERT OR IGNORE INTO student_gamification (user_id) VALUES (?)
            """, (user_id,))
            current_xp = conn.execute("""
                SELECT xp FROM student_gamification WHERE user_id = ?
            """, (user_id,)).fetchone()[0]
            new_xp = current_xp + reward
            conn.execute("""
                UPDATE student_gamification SET xp = ?, level = ? WHERE user_id = ?
            """, (new_xp, calculate_level(new_xp), user_id))
            _credit_coins_in_transaction(
                conn, user_id, coin_reward, f"boss-win:{run_id}",
                "Won a Boss Battle",
            )
        conn.commit()
        return {
            "score": score, "bonus_xp": reward, "bonus_coins": coin_reward,
            "won": won, "newly_completed": True,
        }
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def get_last_boss_run(user_id):
    conn = get_connection()
    try:
        row = conn.execute("""
            SELECT id, topic, difficulty, score, bonus_xp, bonus_coins, completed_at
            FROM arena_boss_runs WHERE user_id = ? AND status = 'completed'
            ORDER BY id DESC LIMIT 1
        """, (user_id,)).fetchone()
        if row is None:
            return None
        return {
            "id": row[0], "topic": row[1], "difficulty": row[2],
            "score": row[3], "bonus_xp": row[4], "bonus_coins": row[5],
            "completed_at": row[6],
        }
    finally:
        conn.close()


QUEST_XP_REWARDS = {
    "daily_questions": 30,
    "daily_accuracy": 40,
    "weekly_topics": 60,
    "weekly_streak": 50,
    "weekly_boss": 75,
}

QUEST_COIN_REWARDS = {
    "daily_questions": 15,
    "daily_accuracy": 20,
    "weekly_topics": 30,
    "weekly_streak": 25,
    "weekly_boss": 30,
}


def _build_quest_progress(conn, user_id, now):
    today_start = datetime.combine(now.date(), datetime.min.time())
    week_start = datetime.combine(
        now.date() - timedelta(days=now.weekday()),
        datetime.min.time(),
    )
    daily_start = today_start.isoformat()
    weekly_start = week_start.isoformat()

    daily_rows = conn.execute("""
        SELECT correct FROM attempts
        WHERE user_id = ? AND created_at >= ?
        ORDER BY created_at, id
    """, (user_id, daily_start)).fetchall()
    weekly_rows = conn.execute("""
        SELECT topic, correct FROM attempts
        WHERE user_id = ? AND created_at >= ?
        ORDER BY created_at, id
    """, (user_id, weekly_start)).fetchall()
    weekly_bosses = conn.execute("""
        SELECT COUNT(*) FROM arena_boss_runs
        WHERE user_id = ? AND status = 'completed' AND completed_at >= ?
    """, (user_id, weekly_start)).fetchone()[0]

    daily_total = len(daily_rows)
    daily_correct = sum(int(row[0]) for row in daily_rows)
    daily_accuracy = daily_correct / daily_total if daily_total else 0.0
    distinct_topics = len({row[0] for row in weekly_rows})
    current_run = max_run = 0
    for _, correct in weekly_rows:
        current_run = current_run + 1 if correct else 0
        max_run = max(max_run, current_run)

    return [
        {
            "id": "daily_questions", "period": "daily", "period_start": now.date().isoformat(),
            "title": "Daily Grinder", "description": "Solve 10 aptitude questions today.",
            "value": min(daily_total, 10), "target": 10,
            "detail": f"{daily_total}/10 questions answered", "complete": daily_total >= 10,
            "reward_xp": QUEST_XP_REWARDS["daily_questions"],
            "reward_coins": QUEST_COIN_REWARDS["daily_questions"],
        },
        {
            "id": "daily_accuracy", "period": "daily", "period_start": now.date().isoformat(),
            "title": "Precision Run", "description": "Reach at least 80% accuracy across 10 or more questions today.",
            "value": min(10, daily_total) if daily_total < 10 else min(10, int(daily_accuracy / 0.8 * 10)),
            "target": 10,
            "detail": f"{daily_total} questions · {daily_accuracy:.0%} accuracy · need 10+ questions",
            "complete": daily_total >= 10 and daily_accuracy >= 0.8,
            "reward_xp": QUEST_XP_REWARDS["daily_accuracy"],
            "reward_coins": QUEST_COIN_REWARDS["daily_accuracy"],
        },
        {
            "id": "weekly_topics", "period": "weekly", "period_start": week_start.date().isoformat(),
            "title": "Topic Explorer", "description": "Complete questions in 3 different topics this week.",
            "value": min(distinct_topics, 3), "target": 3,
            "detail": f"{distinct_topics}/3 topics", "complete": distinct_topics >= 3,
            "reward_xp": QUEST_XP_REWARDS["weekly_topics"],
            "reward_coins": QUEST_COIN_REWARDS["weekly_topics"],
        },
        {
            "id": "weekly_streak", "period": "weekly", "period_start": week_start.date().isoformat(),
            "title": "Five in a Row", "description": "Answer 5 aptitude questions correctly in a row this week.",
            "value": min(max_run, 5), "target": 5,
            "detail": f"Best correct streak this week: {max_run}/5", "complete": max_run >= 5,
            "reward_xp": QUEST_XP_REWARDS["weekly_streak"],
            "reward_coins": QUEST_COIN_REWARDS["weekly_streak"],
        },
        {
            "id": "weekly_boss", "period": "weekly", "period_start": week_start.date().isoformat(),
            "title": "Boss Challenger", "description": "Complete one Boss Battle this week.",
            "value": min(weekly_bosses, 1), "target": 1,
            "detail": f"{weekly_bosses} Boss Battle(s) completed", "complete": weekly_bosses >= 1,
            "reward_xp": QUEST_XP_REWARDS["weekly_boss"],
            "reward_coins": QUEST_COIN_REWARDS["weekly_boss"],
        },
    ]


def get_quest_progress(user_id, now=None):
    now = now or datetime.now()
    conn = get_connection()
    try:
        quests = _build_quest_progress(conn, user_id, now)
        claims = conn.execute("""
            SELECT quest_id, period_start, xp_awarded, coins_awarded
            FROM arena_quest_claims WHERE user_id = ?
        """, (user_id,)).fetchall()
        claim_map = {(row[0], row[1]): (row[2], row[3]) for row in claims}
        for quest in quests:
            key = (quest["id"], quest["period_start"])
            quest["claimed"] = key in claim_map
            quest["claimed_xp"] = claim_map.get(key, (0, 0))[0]
            quest["claimed_coins"] = claim_map.get(key, (0, 0))[1]
        return quests
    finally:
        conn.close()


def claim_quest_reward(user_id, quest_id):
    """Validate current quest progress and atomically award its one-time XP."""
    from database.gamification import calculate_level

    conn = get_connection()
    try:
        conn.execute("BEGIN IMMEDIATE")
        quests = _build_quest_progress(conn, user_id, datetime.now())
        quest = next((item for item in quests if item["id"] == quest_id), None)
        if quest is None or not quest["complete"]:
            conn.rollback()
            return False

        cursor = conn.execute("""
            INSERT OR IGNORE INTO arena_quest_claims
            (user_id, quest_id, period_type, period_start, xp_awarded, coins_awarded, claimed_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            user_id, quest_id, quest["period"], quest["period_start"],
            quest["reward_xp"], quest["reward_coins"], datetime.now().isoformat(),
        ))
        if cursor.rowcount != 1:
            conn.rollback()
            return False

        conn.execute("""
            INSERT OR IGNORE INTO student_gamification (user_id) VALUES (?)
        """, (user_id,))
        current_xp = conn.execute("""
            SELECT xp FROM student_gamification WHERE user_id = ?
        """, (user_id,)).fetchone()[0]
        new_xp = current_xp + quest["reward_xp"]
        conn.execute("""
            UPDATE student_gamification SET xp = ?, level = ? WHERE user_id = ?
        """, (new_xp, calculate_level(new_xp), user_id))
        _credit_coins_in_transaction(
            conn, user_id, quest["reward_coins"],
            f"quest:{quest['period']}:{quest['period_start']}:{quest_id}",
            f"Claimed quest: {quest['title']}",
        )
        conn.commit()
        return {"xp": quest["reward_xp"], "coins": quest["reward_coins"]}
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def get_tournament_run(user_id, tournament_id):
    conn = get_connection()
    try:
        row = conn.execute("""
            SELECT id, status, started_at FROM arena_tournament_runs
            WHERE user_id = ? AND tournament_id = ?
        """, (user_id, tournament_id)).fetchone()
        if row is None:
            return None
        return {"id": row[0], "status": row[1], "started_at": row[2]}
    finally:
        conn.close()


def start_tournament_run(user_id, tournament_id, period_start):
    conn = get_connection()
    try:
        conn.execute("""
            INSERT OR IGNORE INTO arena_tournament_runs
            (user_id, tournament_id, period_start, status, started_at)
            VALUES (?, ?, ?, 'active', ?)
        """, (user_id, tournament_id, period_start, datetime.now().isoformat()))
        conn.commit()
        return get_tournament_run(user_id, tournament_id)
    finally:
        conn.close()


def get_tournament_answers(run_id):
    conn = get_connection()
    try:
        rows = conn.execute("""
            SELECT question_position, question_id, student_answer, correct, time_taken
            FROM arena_tournament_answers WHERE run_id = ?
            ORDER BY question_position
        """, (run_id,)).fetchall()
        return {
            row[0]: {
                "question_id": row[1], "answer": row[2],
                "correct": bool(row[3]), "time_taken": row[4],
            }
            for row in rows
        }
    finally:
        conn.close()


def save_tournament_answer(user_id, run_id, position, question, answer, correct, time_taken=0):
    conn = get_connection()
    try:
        conn.execute("BEGIN IMMEDIATE")
        run = conn.execute("""
            SELECT id FROM arena_tournament_runs
            WHERE id = ? AND user_id = ? AND status = 'active'
        """, (run_id, user_id)).fetchone()
        if run is None:
            conn.rollback()
            return False
        existing = conn.execute("""
            SELECT 1 FROM arena_tournament_answers
            WHERE run_id = ? AND question_position = ?
        """, (run_id, position)).fetchone()
        values = (
            question["id"], answer, int(correct), max(0.0, float(time_taken)),
            datetime.now().isoformat(), run_id, position,
        )
        if existing:
            conn.execute("""
                UPDATE arena_tournament_answers
                SET question_id = ?, student_answer = ?, correct = ?,
                    time_taken = ?, answered_at = ?
                WHERE run_id = ? AND question_position = ?
            """, values)
        else:
            conn.execute("""
                INSERT INTO arena_tournament_answers
                (question_id, student_answer, correct, time_taken, answered_at, run_id, question_position)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, values)
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        conn.rollback()
        return False
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def submit_tournament_run(user_id, run_id):
    """Finalize one weekly tournament submission after all ten answers exist."""
    conn = get_connection()
    try:
        conn.execute("BEGIN IMMEDIATE")
        run = conn.execute("""
            SELECT tournament_id, period_start, status FROM arena_tournament_runs
            WHERE id = ? AND user_id = ?
        """, (run_id, user_id)).fetchone()
        if run is None or run[2] != "active":
            conn.rollback()
            return None
        tournament_id, period_start, _ = run
        total, score = conn.execute("""
            SELECT COUNT(*), COALESCE(SUM(correct), 0)
            FROM arena_tournament_answers WHERE run_id = ?
        """, (run_id,)).fetchone()
        if total != 10:
            conn.rollback()
            return None
        submitted_at = datetime.now().isoformat()
        coin_reward = 10 + score * 5
        conn.execute("""
            INSERT INTO arena_tournament_submissions
            (run_id, user_id, tournament_id, period_start, score, total_questions, coins_awarded, submitted_at)
            VALUES (?, ?, ?, ?, ?, 10, ?, ?)
        """, (run_id, user_id, tournament_id, period_start, score, coin_reward, submitted_at))
        conn.execute("""
            UPDATE arena_tournament_runs SET status = 'submitted' WHERE id = ?
        """, (run_id,))
        _credit_coins_in_transaction(
            conn, user_id, coin_reward, f"tournament:{tournament_id}",
            f"Submitted weekly tournament with score {score}/10",
        )
        conn.commit()
        return {
            "score": score, "total": 10, "coins_awarded": coin_reward,
            "submitted_at": submitted_at,
        }
    except sqlite3.IntegrityError:
        conn.rollback()
        return None
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def get_tournament_submission(user_id, tournament_id):
    conn = get_connection()
    try:
        row = conn.execute("""
            SELECT score, total_questions, coins_awarded, submitted_at
            FROM arena_tournament_submissions
            WHERE user_id = ? AND tournament_id = ?
        """, (user_id, tournament_id)).fetchone()
        if row is None:
            return None
        return {
            "score": row[0], "total": row[1],
            "coins_awarded": row[2], "submitted_at": row[3],
        }
    finally:
        conn.close()


def get_tournament_leaderboard(tournament_id):
    conn = get_connection()
    try:
        rows = conn.execute("""
            SELECT COALESCE(NULLIF(s.student_name, ''), s.username),
                   t.score, t.total_questions, t.submitted_at, t.user_id
            FROM arena_tournament_submissions t
            JOIN students s ON s.id = t.user_id
            WHERE t.tournament_id = ?
            ORDER BY t.score DESC, t.submitted_at ASC,
                     COALESCE(NULLIF(s.student_name, ''), s.username) COLLATE NOCASE ASC
        """, (tournament_id,)).fetchall()
        return [
            {
                "rank": rank, "username": row[0], "score": row[1],
                "total": row[2], "submitted_at": row[3], "user_id": row[4],
            }
            for rank, row in enumerate(rows, start=1)
        ]
    finally:
        conn.close()
