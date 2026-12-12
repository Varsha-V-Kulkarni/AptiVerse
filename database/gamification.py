from database.database import get_connection
from datetime import datetime


def calculate_level(xp):

    if xp >= 700:
        return 5
    elif xp >= 450:
        return 4
    elif xp >= 250:
        return 3
    elif xp >= 100:
        return 2
    else:
        return 1


def award_xp(user_id, correct):

    conn = get_connection()
    cursor = conn.cursor()

    # Create gamification record if missing
    cursor.execute("""
        INSERT OR IGNORE INTO student_gamification
        (user_id)
        VALUES (?)
    """, (user_id,))

    cursor.execute("""
        SELECT xp, current_streak, best_streak
        FROM student_gamification
        WHERE user_id = ?
    """, (user_id,))

    xp, streak, best_streak = cursor.fetchone()

    # Award points
    points = 10 if correct else 2
    streak_bonus = 0

    if correct:
        streak += 1

        if streak % 5 == 0:
            streak_bonus = 25

    else:
        streak = 0

    new_best = max(best_streak, streak)

    new_xp = xp + points + streak_bonus
    new_level = calculate_level(new_xp)

    cursor.execute("""
        UPDATE student_gamification
        SET xp = ?,
            level = ?,
            current_streak = ?,
            best_streak = ?
        WHERE user_id = ?
    """, (
        new_xp,
        new_level,
        streak,
        new_best,
        user_id
    ))

    conn.commit()
    conn.close()

    return {
        "xp_earned": points + streak_bonus,
        "total_xp": new_xp,
        "level": new_level,
        "current_streak": streak,
        "best_streak": new_best
    }


def get_gamification_profile(user_id):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT xp, level, current_streak, best_streak
        FROM student_gamification
        WHERE user_id = ?
    """, (user_id,))

    result = cursor.fetchone()
    conn.close()

    if result is None:
        return {
            "xp": 0,
            "level": 1,
            "current_streak": 0,
            "best_streak": 0
        }

    return {
        "xp": result[0],
        "level": result[1],
        "current_streak": result[2],
        "best_streak": result[3]
    }


def unlock_achievement(user_id, badge_name):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT OR IGNORE INTO achievements
        (user_id, badge_name, unlocked_at)
        VALUES (?, ?, ?)
    """, (
        user_id,
        badge_name,
        datetime.now().isoformat()
    ))

    unlocked = cursor.rowcount == 1

    conn.commit()
    conn.close()

    return unlocked


def get_achievements(user_id):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT badge_name, unlocked_at
        FROM achievements
        WHERE user_id = ?
        ORDER BY id
    """, (user_id,))

    results = cursor.fetchall()
    conn.close()

    return [
        {"badge": row[0], "unlocked_at": row[1]}
        for row in results
    ]

def get_leaderboard():

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            COALESCE(NULLIF(s.student_name, ''), s.username),
            COALESCE(g.xp, 0),
            COALESCE(g.level, 1),
            COALESCE(g.current_streak, 0),
            COALESCE(g.best_streak, 0)

        FROM students s

        LEFT JOIN student_gamification g
        ON s.id = g.user_id

        ORDER BY
            COALESCE(g.xp, 0) DESC,
            COALESCE(g.best_streak, 0) DESC,
            COALESCE(NULLIF(s.student_name, ''), s.username) COLLATE NOCASE ASC
    """)

    rows = cursor.fetchall()
    conn.close()

    leaderboard = []

    for rank, row in enumerate(rows, start=1):

        leaderboard.append({
            "rank": rank,
            "username": row[0],
            "xp": row[1],
            "level": row[2],
            "current_streak": row[3],
            "best_streak": row[4]
        })

    return leaderboard
