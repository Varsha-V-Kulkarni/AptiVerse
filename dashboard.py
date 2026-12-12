import html

from localization import st

from database.database import get_student_attempts
from database.gamification import (
    get_gamification_profile,
    get_achievements,
    get_leaderboard,
)
from database.arena import get_arena_coin_balance


LEVEL_THRESHOLDS = {
    1: 0,
    2: 100,
    3: 250,
    4: 450,
    5: 700,
}


def _level_progress(xp, level):
    current_floor = LEVEL_THRESHOLDS.get(level, 700)
    next_floor = LEVEL_THRESHOLDS.get(level + 1)

    if next_floor is None:
        return 1.0, "Maximum level reached"

    progress = (xp - current_floor) / (next_floor - current_floor)
    remaining = max(next_floor - xp, 0)
    return min(max(progress, 0.0), 1.0), f"{remaining} XP to Level {level + 1}"


def _open_adaptive_quiz():
    st.session_state.page = "Adaptive Quiz"
    st.session_state.nav_selection = "Adaptive Quiz"


def display_student_dashboard(user_id, username):
    attempts = get_student_attempts(user_id)
    profile = get_gamification_profile(user_id)
    achievements = get_achievements(user_id)
    leaderboard = get_leaderboard()
    coin_balance = get_arena_coin_balance(user_id)

    total_attempts = len(attempts)
    correct_answers = sum(int(attempt["correct"]) for attempt in attempts)
    accuracy = (correct_answers / total_attempts * 100) if total_attempts else 0
    average_time = (
        sum(float(attempt["time_taken"] or 0) for attempt in attempts) / total_attempts
        if total_attempts else 0
    )
    student_rank = next(
        (
            student["rank"]
            for student in leaderboard
            if student["username"].lower() == username.lower()
        ),
        None,
    )
    progress, level_hint = _level_progress(profile["xp"], profile["level"])

    topic_stats = {}
    for attempt in attempts:
        topic = attempt["topic"]
        stats = topic_stats.setdefault(topic, {"total": 0, "correct": 0})
        stats["total"] += 1
        stats["correct"] += int(attempt["correct"])

    topic_data = [
        {
            "topic": topic,
            "total": stats["total"],
            "correct": stats["correct"],
            "accuracy": stats["correct"] / stats["total"] * 100,
        }
        for topic, stats in topic_stats.items()
    ]
    topic_data.sort(key=lambda item: (item["accuracy"], -item["total"]))

    safe_username = html.escape(str(username))
    st.markdown(
        f"""
        <div class="dashboard-eyebrow">YOUR LEARNING SPACE</div>
        <h1 class="dashboard-title">Welcome back, {safe_username}</h1>
        <p class="dashboard-subtitle">A little focused practice today moves you closer to your placement goal.</p>
        """,
        unsafe_allow_html=True,
    )

    with st.container(key="dashboard_hero"):
        left, right = st.columns([1.5, 0.8], vertical_alignment="center")
        with left:
            st.markdown(
                """
                <div class="hero-kicker">YOUR NEXT MOVE</div>
                <div class="hero-title">Build momentum, one question at a time.</div>
                <div class="hero-copy">Jump into an adaptive session and let AptiVerse tune the challenge to your progress.</div>
                """,
                unsafe_allow_html=True,
            )
            st.button(
                "Start adaptive practice  →",
                key="dashboard_start_practice",
                on_click=_open_adaptive_quiz,
            )
        with right:
            st.markdown(
                f"""
                <div class="level-panel">
                  <div class="level-panel-top"><span>LEVEL {profile['level']}</span><span>{profile['xp']} XP</span></div>
                  <div class="level-panel-title">Your progress</div>
                  <div class="level-track"><span style="width:{progress * 100:.1f}%"></span></div>
                  <div class="level-panel-hint">{html.escape(level_hint)}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    metric_cols = st.columns(4)
    metric_cols[0].metric("Questions practiced", total_attempts)
    metric_cols[1].metric("Accuracy", f"{accuracy:.0f}%")
    metric_cols[2].metric("AptiCoins", coin_balance)
    metric_cols[3].metric("Current streak", f"{profile['current_streak']} days")

    st.markdown('<div class="section-heading">Your progress</div>', unsafe_allow_html=True)
    left, right = st.columns([1.25, 0.75], gap="large")

    with left:
        st.markdown('<div class="section-subheading">Topic mastery</div>', unsafe_allow_html=True)
        if topic_data:
            for item in topic_data:
                topic_col, score_col = st.columns([0.72, 0.28], vertical_alignment="center")
                with topic_col:
                    st.markdown(
                        f"<div class='topic-name'>{html.escape(str(item['topic']))}</div>"
                        f"<div class='topic-detail'>{item['total']} questions · {item['correct']} correct</div>",
                        unsafe_allow_html=True,
                    )
                    st.progress(item["accuracy"] / 100)
                with score_col:
                    st.markdown(
                        f"<div class='topic-score'>{item['accuracy']:.0f}%</div>",
                        unsafe_allow_html=True,
                    )
        else:
            st.markdown(
                "<div class='empty-state'><strong>Your learning map starts here.</strong><br>Complete a few practice questions to see your strongest topics and where to focus next.</div>",
                unsafe_allow_html=True,
            )
            st.button(
                "Explore the adaptive quiz  →",
                key="dashboard_empty_practice",
                on_click=_open_adaptive_quiz,
            )

    with right:
        weakest = topic_data[0] if topic_data else None
        strongest = topic_data[-1] if topic_data else None
        with st.container(border=True):
            st.markdown('<div class="section-subheading">Your insight</div>', unsafe_allow_html=True)
            if weakest and len(topic_data) > 1:
                st.markdown(
                    f"<div class='insight-label'>FOCUS NEXT</div><div class='insight-title'>{html.escape(str(weakest['topic']))}</div><div class='insight-copy'>{weakest['accuracy']:.0f}% accuracy so far. A short review session can strengthen this skill.</div>",
                    unsafe_allow_html=True,
                )
                st.divider()
                st.markdown(
                    f"<div class='insight-label'>YOUR STRONGEST TOPIC</div><div class='insight-title'>{html.escape(str(strongest['topic']))}</div><div class='insight-copy'>{strongest['accuracy']:.0f}% accuracy across {strongest['total']} questions.</div>",
                    unsafe_allow_html=True,
                )
            elif weakest:
                st.markdown(
                    f"<div class='insight-label'>FIRST TOPIC TO MASTER</div><div class='insight-title'>{html.escape(str(weakest['topic']))}</div><div class='insight-copy'>{weakest['total']} questions attempted · {weakest['accuracy']:.0f}% accuracy.</div>",
                    unsafe_allow_html=True,
                )
            else:
                st.markdown(
                    "<div class='insight-title'>Ready when you are.</div><div class='insight-copy'>Start practicing to unlock personalized topic insights.</div>",
                    unsafe_allow_html=True,
                )

    st.markdown('<div class="section-heading">Your activity</div>', unsafe_allow_html=True)
    activity_col, social_col = st.columns([1.25, 0.75], gap="large")

    with activity_col:
        st.markdown('<div class="section-subheading">Recent practice</div>', unsafe_allow_html=True)
        if attempts:
            for attempt in reversed(attempts[-4:]):
                is_correct = bool(attempt["correct"])
                status = "Correct" if is_correct else "Review"
                status_class = "activity-good" if is_correct else "activity-review"
                created = str(attempt["created_at"] or "")
                try:
                    date_label = created.replace("T", " ")[:16]
                except (TypeError, ValueError):
                    date_label = "Recent"
                with st.container(border=True):
                    row_left, row_right = st.columns([0.78, 0.22], vertical_alignment="center")
                    with row_left:
                        st.markdown(
                            f"<div class='activity-title'>{html.escape(str(attempt['topic']))}</div><div class='activity-meta'>{html.escape(str(attempt['difficulty']))} · {html.escape(date_label)}</div>",
                            unsafe_allow_html=True,
                        )
                    with row_right:
                        st.markdown(
                            f"<div class='activity-status {status_class}'>{status}</div>",
                            unsafe_allow_html=True,
                        )
        else:
            st.caption("Your recent questions will appear here after your first practice session.")

    with social_col:
        with st.container(border=True):
            st.markdown('<div class="section-subheading">Leaderboard</div>', unsafe_allow_html=True)
            if student_rank is None:
                st.caption("Practice to join the leaderboard.")
            else:
                st.markdown(
                    f"<div class='rank-callout'><span>YOUR RANK</span><strong>#{student_rank}</strong></div>",
                    unsafe_allow_html=True,
                )
            for student in leaderboard[:3]:
                is_current = student["username"].lower() == username.lower()
                row_class = "leader-row leader-current" if is_current else "leader-row"
                st.markdown(
                    f"<div class='{row_class}'><span><b>#{student['rank']}</b> {html.escape(str(student['username']))}</span><span>{student['xp']} XP</span></div>",
                    unsafe_allow_html=True,
                )

    st.markdown('<div class="section-heading">Milestones</div>', unsafe_allow_html=True)
    if achievements:
        achievement_cols = st.columns(min(len(achievements), 4))
        for index, achievement in enumerate(achievements[:4]):
            with achievement_cols[index]:
                st.markdown(
                    f"<div class='achievement-chip'><span class='achievement-mark'>✦</span><span>{html.escape(str(achievement['badge']))}</span></div>",
                    unsafe_allow_html=True,
                )
        if len(achievements) > 4:
            st.caption(f"And {len(achievements) - 4} more achievements in your profile.")
    else:
        st.caption("Your first achievement is waiting. Keep practicing to unlock it.")

    st.caption(f"Average answer time: {average_time:.1f} seconds · {total_attempts - correct_answers} questions to revisit")
