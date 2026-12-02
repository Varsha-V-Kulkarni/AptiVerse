"""Weekly AptiVerse Arena tournament challenge and leaderboard."""

import random
import time
from datetime import date, timedelta

from localization import st, localize_question

from database.arena import (
    get_tournament_answers,
    get_tournament_leaderboard,
    get_tournament_run,
    get_tournament_submission,
    save_tournament_answer,
    start_tournament_run,
    submit_tournament_run,
)
from database.gamification import award_xp
from question_bank.question_engine import load_questions, record_attempt


TOURNAMENT_QUESTION_COUNT = 10
TOURNAMENT_TOPICS = (
    "Probability",
    "Percentages",
    "Time and Work",
    "Logical Reasoning",
    "Verbal Ability",
    "Data Interpretation",
)


def _current_tournament():
    today = date.today()
    monday = today - timedelta(days=today.weekday())
    return monday, f"aptiverse-weekly-{monday.isoformat()}"


def _weekly_questions(period_start):
    """Build one stable 10-question set shared by all students this week."""
    all_questions = load_questions()
    rng = random.Random(period_start.toordinal())
    selected = []
    for topic in TOURNAMENT_TOPICS:
        topic_questions = [q for q in all_questions if q["topic"] == topic]
        selected.append(rng.choice(topic_questions))
    selected_ids = {question["id"] for question in selected}
    remaining = [q for q in all_questions if q["id"] not in selected_ids]
    selected.extend(rng.sample(remaining, TOURNAMENT_QUESTION_COUNT - len(selected)))
    rng.shuffle(selected)
    return selected


def _show_leaderboard(tournament_id, user_id):
    leaderboard = get_tournament_leaderboard(tournament_id)
    st.markdown("### 🏆 Tournament Rankings")
    if not leaderboard:
        st.info("No submissions yet. Be the first to enter this week's tournament!")
        return

    podium = st.columns(3)
    podium_order = sorted(leaderboard[:3], key=lambda row: row["rank"])
    medals = {1: "🥇", 2: "🥈", 3: "🥉"}
    for column, row in zip(podium, podium_order):
        with column:
            st.metric(
                f"{medals[row['rank']]} #{row['rank']} · {row['username']}",
                f"{row['score']}/{row['total']}",
            )

    own_rank = next((row["rank"] for row in leaderboard if row["user_id"] == user_id), None)
    if own_rank:
        st.info(f"Your current rank: **#{own_rank}**")
    st.dataframe(
        [
            {"Rank": row["rank"], "Student": row["username"], "Score": f"{row['score']}/{row['total']}", "Submitted": row["submitted_at"]}
            for row in leaderboard
        ],
        hide_index=True,
        use_container_width=True,
    )


def display_weekly_tournament(user_id):
    period_start, tournament_id = _current_tournament()
    questions = _weekly_questions(period_start)
    question_map = {question["id"]: question for question in questions}

    st.markdown("## 🏁 Weekly Tournament")
    st.caption(f"New challenge every Monday · Week of {period_start.strftime('%d %B %Y')} · Same 10 questions for everyone")
    st.caption("Submitting earns 10 AptiCoins plus 5 coins for each correct answer.")
    submission = get_tournament_submission(user_id, tournament_id)
    if submission:
        st.success(
            f"Your submission is locked: **{submission['score']}/{submission['total']}** · "
            f"+{submission['coins_awarded']} AptiCoins earned"
        )
        _show_leaderboard(tournament_id, user_id)
        return

    run = get_tournament_run(user_id, tournament_id)
    if run is None:
        st.write("Answer the weekly 10-question challenge and submit once to enter the rankings.")
        if st.button("Enter This Week's Tournament", type="primary", use_container_width=True):
            start_tournament_run(user_id, tournament_id, period_start.isoformat())
            st.rerun()
        _show_leaderboard(tournament_id, user_id)
        return

    answers = get_tournament_answers(run["id"])
    position_key = f"tournament_position_{run['id']}"
    if position_key not in st.session_state:
        unanswered = [index for index in range(1, 11) if index not in answers]
        st.session_state[position_key] = unanswered[0] if unanswered else 10
    position = min(10, max(1, st.session_state[position_key]))
    question = questions[position - 1]
    display_question = localize_question(question)

    st.progress(len(answers) / TOURNAMENT_QUESTION_COUNT)
    st.caption(f"Question {position} of 10 · {len(answers)}/10 answered")
    with st.container(border=True):
        st.markdown(f"**{display_question['topic']} · {display_question['difficulty']}**")
        st.markdown(f"### {display_question['question']}")
        saved = answers.get(position)
        choice_key = f"tournament_choice_{run['id']}_{position}"
        started_key = f"tournament_started_{run['id']}_{position}"
        if started_key not in st.session_state:
            st.session_state[started_key] = time.time()
        selected = st.radio(
            "Choose or change your answer",
            question["options"],
            index=(question["options"].index(saved["answer"]) if saved else None),
            key=choice_key,
            format_func=lambda choice: display_question.get("_option_labels", {}).get(choice, choice),
        )
        if selected is not None and (saved is None or selected != saved["answer"]):
            correct = selected.strip().casefold() == question["answer"].strip().casefold()
            elapsed = max(0.0, time.time() - st.session_state[started_key])
            if save_tournament_answer(
                user_id, run["id"], position, question, selected, correct, elapsed
            ):
                st.rerun()
            else:
                st.warning("This tournament entry is already submitted.")

    prev_col, next_col = st.columns(2)
    if prev_col.button("← Previous question", key=f"tournament_prev_{run['id']}_{position}", disabled=position == 1, use_container_width=True):
        st.session_state[position_key] = position - 1
        st.rerun()
    if next_col.button("Next question →", key=f"tournament_next_{run['id']}_{position}", disabled=position == 10, use_container_width=True):
        st.session_state[position_key] = position + 1
        st.rerun()

    if len(answers) == TOURNAMENT_QUESTION_COUNT:
        st.success("All ten answers are saved. Review them, then submit your tournament entry.")
        if st.button("Submit Tournament Entry", type="primary", key=f"tournament_submit_{run['id']}", use_container_width=True):
            result = submit_tournament_run(user_id, run["id"])
            if result:
                for answer_position, saved in answers.items():
                    question_for_attempt = question_map[saved["question_id"]]
                    record_attempt(
                        user_id,
                        question_for_attempt,
                        saved["answer"],
                        saved["time_taken"],
                    )
                    award_xp(user_id, saved["correct"])
                st.session_state["weekly_tournament_result"] = result
                st.rerun()
            st.warning("This tournament entry has already been submitted.")
    else:
        st.caption(f"{TOURNAMENT_QUESTION_COUNT - len(answers)} question(s) unanswered. Submit unlocks after all ten are answered.")

    _show_leaderboard(tournament_id, user_id)
