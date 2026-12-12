"""Streamlit page for the first AptiVerse Arena module: Daily Challenges."""

from datetime import date
import time

from localization import st, localize_question

from database.arena import (
    award_daily_completion_bonus,
    get_daily_challenge_questions,
    get_daily_progress,
    save_daily_answer,
)
from database.gamification import award_xp
from question_bank.question_engine import record_attempt


DAILY_BONUS_XP = 50
DAILY_BONUS_COINS = 20


def display_daily_challenges(user_id, username):
    today = date.today()
    questions = get_daily_challenge_questions(today)
    progress = get_daily_progress(user_id, today)

    last_feedback = st.session_state.pop("arena_daily_last_feedback", None)
    if last_feedback:
        st.info(last_feedback)

    st.markdown("## 🌟 Daily Challenges")
    st.caption(f"A fresh five-question run · {today.strftime('%A, %d %B %Y')}")

    st.markdown("### Today's run")
    st.progress(len(progress["answers"]) / 5)
    st.caption(
        f"{len(progress['answers'])} of 5 questions completed · Five topics · "
        f"+{DAILY_BONUS_XP} bonus XP · +{DAILY_BONUS_COINS} AptiCoins"
    )

    if progress["completed"]:
        st.success("Daily challenge complete!")
        if progress["reward_claimed"]:
            st.info(f"Claimed: +{progress['bonus_xp']} XP · +{progress['bonus_coins']} AptiCoins")
        elif award_daily_completion_bonus(user_id, today, DAILY_BONUS_XP):
            st.balloons()
            st.rerun()
        else:
            st.info("Your completion reward was already claimed.")
        correct_count = sum(answer["correct"] for answer in progress["answers"].values())
        st.write(f"Score: **{correct_count}/5** correct")
        return

    answered_positions = set(progress["answers"])
    position = next(i for i in range(1, 6) if i not in answered_positions)
    question = questions[position - 1]
    display_question = localize_question(question)
    started_key = f"arena_daily_started_{today.isoformat()}_{position}"
    if started_key not in st.session_state:
        st.session_state[started_key] = time.time()

    with st.container(border=True):
        st.markdown(f"**QUESTION {position} OF 5** · {question['topic']} · {question['difficulty']}")
        st.markdown(f"### {display_question['question']}")
        with st.form(f"arena_daily_form_{today.isoformat()}_{position}"):
            answer = st.radio(
                "Choose your answer",
                question["options"],
                index=None,
                key=f"arena_daily_answer_{today.isoformat()}_{position}",
                format_func=lambda choice: display_question.get("_option_labels", {}).get(choice, choice),
            )
            submitted = st.form_submit_button("Lock in answer", use_container_width=True)

        if submitted:
            if answer is None:
                st.warning("Choose an answer before submitting.")
            else:
                correct = answer.strip().casefold() == question["answer"].strip().casefold()
                saved = save_daily_answer(
                    user_id, today, position, question, answer, correct
                )
                if not saved:
                    st.warning("This question has already been submitted.")
                    st.rerun()

                elapsed = max(0.0, time.time() - st.session_state[started_key])
                record_attempt(user_id, question, answer, elapsed)
                xp_result = award_xp(user_id, correct)
                if correct:
                    st.session_state["arena_daily_last_feedback"] = (
                        f"Correct! +{xp_result['xp_earned']} XP. {display_question.get('explanation', '')}"
                    )
                else:
                    st.session_state["arena_daily_last_feedback"] = (
                        f"Not quite. The answer is **{display_question.get('_display_answer', question['answer'])}**. "
                        f"{display_question.get('explanation', '')}"
                    )
                st.rerun()

    st.caption(f"Signed in as {username} · Each daily question can be submitted once.")
