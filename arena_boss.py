"""Topic boss battles for the AptiVerse Arena."""

import random
import time

from localization import st, localize_question

from database.arena import (
    create_boss_run,
    finish_boss_run,
    get_active_boss_run,
    get_boss_answers,
    get_last_boss_run,
    save_boss_answer,
)
from database.gamification import award_xp, unlock_achievement
from question_bank.question_engine import load_questions, record_attempt


BOSS_TOPICS = (
    "Probability",
    "Percentages",
    "Time and Work",
    "Logical Reasoning",
    "Verbal Ability",
    "Data Interpretation",
)
BOSS_DIFFICULTIES = ("Easy", "Medium", "Hard")
BOSS_DURATION_SECONDS = 5 * 60
BOSS_WIN_SCORE = 7
BOSS_WIN_XP = 100


def _question_lookup():
    return {question["id"]: question for question in load_questions()}


def _unlock_boss_badge(user_id, topic):
    return unlock_achievement(user_id, f"Boss Slayer: {topic}")


def _record_boss_answers_once(user_id, run_id, question_map):
    for saved in get_boss_answers(run_id).values():
        question = question_map[saved["question_id"]]
        record_attempt(user_id, question, saved["answer"], saved["time_taken"])
        award_xp(user_id, saved["correct"])


@st.fragment(run_every="1s")
def _active_boss_panel(user_id, run, question_map):
    run_id = run["id"]
    questions = [question_map[qid] for qid in run["question_ids"]]
    answers = get_boss_answers(run_id)
    remaining = max(0, int(run["deadline_at"] - time.time()))

    st.markdown(f"### 👾 {run['topic']} Boss · {run['difficulty']}")
    st.progress(len(answers) / 10)
    mins, secs = divmod(remaining, 60)
    st.metric("Time remaining", f"{mins:02d}:{secs:02d}")

    if remaining == 0:
        result = finish_boss_run(run_id, BOSS_WIN_XP)
        if result and result.get("newly_completed"):
            _record_boss_answers_once(user_id, run_id, question_map)
        if result and result["won"]:
            _unlock_boss_badge(user_id, run["topic"])
        if result:
            st.session_state["arena_boss_result"] = {
                **result, "topic": run["topic"], "difficulty": run["difficulty"]
            }
        st.rerun()
        return

    position_key = f"boss_current_position_{run_id}"
    if position_key not in st.session_state:
        unanswered = [index for index in range(1, 11) if index not in answers]
        st.session_state[position_key] = unanswered[0] if unanswered else 10
    position = min(10, max(1, st.session_state[position_key]))
    st.caption(f"Question {position} of 10 · {len(answers)} answered")
    question = questions[position - 1]
    display_question = localize_question(question)

    with st.container(border=True):
        st.markdown(f"**BOSS QUESTION {position}/10**")
        st.markdown(f"### {display_question['question']}")
        saved_answer = answers.get(position)
        started_key = f"boss_started_{run_id}_{position}"
        if started_key not in st.session_state:
            st.session_state[started_key] = time.time()
        choice_key = f"boss_choice_{run_id}_{position}"
        selected = st.radio(
            "Choose or change your answer",
            question["options"],
            index=(question["options"].index(saved_answer["answer"]) if saved_answer else None),
            key=choice_key,
            format_func=lambda choice: display_question.get("_option_labels", {}).get(choice, choice),
        )
        if selected is not None and (saved_answer is None or selected != saved_answer["answer"]):
            correct = selected.strip().casefold() == question["answer"].strip().casefold()
            elapsed = max(0.0, time.time() - st.session_state[started_key])
            saved = save_boss_answer(
                user_id, run_id, position, question, selected, correct, elapsed
            )
            if not saved:
                st.warning("The timer ended or this battle was already submitted.")
                st.rerun()
                return
            st.rerun()

        previous_col, next_col = st.columns(2)
        if previous_col.button(
            "← Previous", key=f"boss_previous_{run_id}_{position}",
            disabled=position == 1, use_container_width=True
        ):
            st.session_state[position_key] = position - 1
            st.rerun()
        if next_col.button(
            "Next →", key=f"boss_next_{run_id}_{position}",
            disabled=position == 10, use_container_width=True
        ):
            st.session_state[position_key] = position + 1
            st.rerun()

        if len(answers) == 10:
            st.success("All ten questions are answered. Review them with Previous/Next, then submit when you’re ready.")
            if st.button("Submit Challenge", key=f"boss_submit_challenge_{run_id}", type="primary", use_container_width=True):
                result = finish_boss_run(run_id, BOSS_WIN_XP)
                if result and result.get("newly_completed"):
                    _record_boss_answers_once(user_id, run_id, question_map)
                if result and result["won"]:
                    _unlock_boss_badge(user_id, run["topic"])
                if result:
                    st.session_state["arena_boss_result"] = {
                        **result, "topic": run["topic"], "difficulty": run["difficulty"]
                    }
                st.rerun()
        else:
            st.caption(f"{10 - len(answers)} question(s) still need an answer before you can submit the challenge.")


def display_boss_battles(user_id):
    st.markdown("## 👹 Boss Battles")
    st.caption("Choose a topic and difficulty, then answer ten questions before the timer runs out.")

    feedback = st.session_state.pop("boss_last_feedback", None)
    if feedback:
        st.info(feedback)

    run = get_active_boss_run(user_id)
    question_map = _question_lookup()

    if run:
        st.warning(f"Battle in progress: **{run['topic']} · {run['difficulty']}**. Your timer continues if you leave this page.")
        _active_boss_panel(user_id, run, question_map)
        return

    last_run = get_last_boss_run(user_id)
    if last_run:
        won = last_run["score"] >= BOSS_WIN_SCORE
        with st.container(border=True):
            st.markdown(f"#### Last battle: {last_run['topic']} · {last_run['difficulty']}")
            st.write(f"Score: **{last_run['score']}/10**")
            if won:
                st.success(
                    f"Boss defeated! +{last_run['bonus_xp']} XP · "
                    f"+{last_run['bonus_coins']} AptiCoins · Badge: Boss Slayer: {last_run['topic']}"
                )
            else:
                st.info(f"You need {BOSS_WIN_SCORE}/10 correct to defeat this boss. Try again!")

    with st.container(border=True):
        st.markdown("### Prepare for battle")
        topic = st.selectbox("Choose your boss", BOSS_TOPICS, key="arena_boss_topic")
        difficulty = st.selectbox("Choose difficulty", BOSS_DIFFICULTIES, key="arena_boss_difficulty")
        st.caption(
            f"10 questions · 5 minutes · Win with at least {BOSS_WIN_SCORE}/10 · "
            f"+{BOSS_WIN_XP} bonus XP · +50 AptiCoins"
        )
        if st.button("Start Boss Battle", type="primary", use_container_width=True):
            pool = [
                question for question in question_map.values()
                if question["topic"] == topic and question["difficulty"] == difficulty
            ]
            if len(pool) < 10:
                st.error("There are not enough questions at this level to start this battle.")
                return
            selected = random.sample(pool, 10)
            create_boss_run(
                user_id,
                topic,
                difficulty,
                [question["id"] for question in selected],
                BOSS_DURATION_SECONDS,
            )
            st.rerun()
