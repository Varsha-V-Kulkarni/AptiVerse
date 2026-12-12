"""Company dashboard and aptitude/technical practice interface."""
from datetime import date
import time
import uuid

import streamlit as st

from .company_config import CATEGORY_LABELS, get_company_config, list_companies
from .company_database import claim_company_xp, get_company_analytics, get_company_progress, save_mcq_attempt
from .company_engine import filter_questions, list_topics, score_answers, select_random_questions
from .coding_engine import display_coding_practice
from .mock_test import display_mock_test
from database.gamification import unlock_achievement
from localization import tr


def _clock(started_at, allowance):
    remaining = max(0, allowance - int(time.time() - started_at))
    st.caption(f"Time remaining: {remaining // 60:02d}:{remaining % 60:02d}")
    if remaining == 0:
        st.warning("Time is up. Submit to see your result.")


if hasattr(st, "fragment"):
    _render_clock = st.fragment(run_every="1s")(_clock)
else:
    _render_clock = _clock


def _complete_mcq_session(user_id, config, category, session):
    questions = session["questions"]
    elapsed = max(0, int(time.time() - session["started_at"]))
    result = score_answers(questions, session["answers"])
    result["time_taken"] = elapsed
    for question in questions:
        save_mcq_attempt(user_id, config["name"], question,
                         session["answers"].get(question["id"]), elapsed / max(1, len(questions)))
    session["result"] = result
    session["completed"] = True
    day_key = date.today().isoformat()
    if claim_company_xp(user_id, f"practice:{config['slug']}:{category}:{day_key}", 20):
        st.toast("+20 XP · First company practice session completed today")


def _accuracy(data):
    return round(100 * data["correct"] / data["attempts"], 1) if data["attempts"] else 0.0


def _display_mcq_practice(user_id, company, category):
    config = get_company_config(company)
    label = CATEGORY_LABELS[category]
    st.markdown(f"#### {label} practice")
    topics = list_topics(company, category)
    if not topics:
        st.info("No questions are available for this category yet.")
        return
    first, second, third = st.columns(3)
    with first:
        topic_choice = st.selectbox("Topic", ["All topics", *topics], key=f"{company}_{category}_topic")
    with second:
        difficulty = st.selectbox("Difficulty", ["All", "easy", "medium", "hard"], key=f"{company}_{category}_difficulty")
    with third:
        mode = st.selectbox("Mode", ["Practice", "Timed"], key=f"{company}_{category}_mode")
    count = st.selectbox("Questions in session", [5, 10, 15], key=f"{company}_{category}_count")
    topic = None if topic_choice == "All topics" else topic_choice
    difficulty_filter = None if difficulty == "All" else difficulty
    available = filter_questions(company, category, topic, difficulty_filter)
    st.caption(f"{len(available)} questions match your filters. Timed mode allows 60 seconds per selected question.")
    state_key = f"company_session_{user_id}_{company}_{category}"
    if st.button("Start new session", type="primary", key=f"{company}_{category}_start"):
        selected = select_random_questions(company, category, count, topic, difficulty_filter)
        if not selected:
            st.error("There are no questions for this combination. Change a filter and try again.")
        else:
            st.session_state[state_key] = {
                "questions": selected, "answers": {}, "index": 0,
                "started_at": time.time(), "timed": mode == "Timed", "completed": False,
                "attempt_id": uuid.uuid4().hex,
            }

    session = st.session_state.get(state_key)
    if not session:
        st.info("Choose your filters, then start a session.")
        return
    if session["completed"]:
        result = session["result"]
        st.success(f"Session submitted · {result['correct']}/{result['total']} correct · {result['accuracy']}% accuracy · {result['time_taken']} sec")
        for number, item in enumerate(session["questions"], 1):
            answer = session["answers"].get(item["id"])
            correct = str(answer or "").strip().casefold() == item["correct_answer"].strip().casefold()
            with st.expander(f"{number}. {'Correct' if correct else 'Review'} · {item['topic']}"):
                st.write(item["question"])
                st.write(f"Your answer: {answer or 'Not answered'}")
                st.write(f"Correct answer: {item['correct_answer']}")
                st.write(item["explanation"])
        return

    questions = session["questions"]
    index = min(session["index"], len(questions) - 1)
    if session["timed"]:
        allowance = len(questions) * 60
        _render_clock(session["started_at"], allowance)
        if time.time() - session["started_at"] >= allowance:
            st.info("Time is up. Your answers are locked; submit to see the result.")
            if st.button("Submit timed session", type="primary", key=f"{state_key}_timed_submit"):
                _complete_mcq_session(user_id, config, category, session)
                st.rerun()
            return
    item = questions[index]
    st.progress((index + 1) / len(questions), text=f"Question {index + 1} of {len(questions)}")
    st.markdown(f"### {item['question']}")
    selected = st.radio(
        "Choose an answer", item["options"],
        index=item["options"].index(session["answers"][item["id"]]) if session["answers"].get(item["id"]) in item["options"] else None,
        key=f"{state_key}_{session['attempt_id']}_{item['id']}_answer",
        label_visibility="collapsed",
    )
    if selected is not None:
        session["answers"][item["id"]] = selected
    previous, next_col, submit_col = st.columns([1, 1, 1.4])
    with previous:
        if st.button("← Previous", disabled=index == 0, key=f"{state_key}_prev"):
            session["index"] = index - 1
            st.rerun()
    with next_col:
        if st.button("Next →", disabled=index == len(questions) - 1, key=f"{state_key}_next"):
            session["index"] = index + 1
            st.rerun()
    with submit_col:
        if st.button("Submit session", type="primary", key=f"{state_key}_submit"):
            _complete_mcq_session(user_id, config, category, session)
            st.rerun()


def _show_company_card(user_id, config):
    progress = get_company_progress(user_id, config["name"])
    with st.container(border=True):
        st.markdown(f"### {config['name']}")
        st.caption(config["description"])
        cols = st.columns(3)
        for col, category in zip(cols, ("aptitude", "technical", "coding")):
            if category == "coding":
                done = progress["coding_attempts"]
                percent = min(done / 10, 1.0)
            else:
                done = progress[category]["attempts"]
                percent = min(done / 30, 1.0)
            col.caption(f"{CATEGORY_LABELS[category]} · {done} done")
            col.progress(percent)
        if st.button("Start preparation", key=f"company_open_{config['slug']}", use_container_width=True):
            st.session_state["company_selected"] = config["slug"]
            st.rerun()


def _show_analytics(user_id, company):
    progress = get_company_progress(user_id, company)
    analytics = get_company_analytics(user_id, company)
    if progress["aptitude"]["attempts"] and progress["technical"]["attempts"] and progress["coding_attempts"]:
        badge = f"Company Prep: {company} Complete"
        newly_unlocked = unlock_achievement(user_id, badge)
        if newly_unlocked:
            st.success(f"Achievement unlocked: {badge}")
        else:
            st.caption(f"Achievement earned: {badge}")
    cols = st.columns(4)
    cols[0].metric("Questions attempted", progress["total_attempts"])
    cols[1].metric("Accuracy", f"{progress['accuracy']}%")
    cols[2].metric("Coding submissions", progress["coding_attempts"])
    cols[3].metric("Best mock", f"{progress['best_mock_score']}%")
    readiness = round((0.25 * min(progress["aptitude"]["attempts"] / 30, 1)
                       + 0.25 * min(progress["technical"]["attempts"] / 30, 1)
                       + 0.20 * min(progress["coding_attempts"] / 10, 1)
                       + 0.30 * progress["accuracy"] / 100) * 100)
    st.markdown("#### Practice readiness")
    st.progress(readiness / 100, text=f"{readiness}% · AptiVerse practice indicator")
    st.caption("Calculated from category coverage (70%) and recorded MCQ accuracy (30%). It is a learning progress indicator, not a hiring or selection probability.")
    left, right = st.columns(2)
    with left:
        st.markdown("**Strongest topics**")
        if analytics["strongest_topics"]:
            for item in analytics["strongest_topics"]:
                st.caption(f"{item['topic']} · {item['accuracy']}% across {item['attempts']} attempts")
        else:
            st.caption("Complete some MCQs to see topic results.")
    with right:
        st.markdown("**Topics to revisit**")
        if analytics["weakest_topics"]:
            for item in analytics["weakest_topics"]:
                st.caption(f"{item['topic']} · {item['accuracy']}% across {item['attempts']} attempts")
        else:
            st.caption("Complete some MCQs to see topic results.")
    if analytics["mock_tests"]:
        st.markdown("**Recent mock tests**")
        for test in analytics["mock_tests"]:
            st.write(f"{test['score']}% · {test['correct']}/{test['total']} correct · {int(test['time_taken'])} sec · {test['completed_at'][:16]}")


def display_company_preparation(user_id):
    st.title(f"🏢 {tr('Company-Wise Preparation')}")
    st.caption("Focused placement practice for five companies. Question sets are AptiVerse simulations, not official hiring papers.")
    companies = list_companies()
    selected = st.session_state.get("company_selected")
    if not selected:
        st.markdown("### Choose a preparation track")
        for start in range(0, len(companies), 2):
            row = st.columns(2)
            for col, config in zip(row, companies[start:start + 2]):
                with col:
                    _show_company_card(user_id, config)
        return

    config = get_company_config(selected)
    if st.button("← All companies", key="company_back"):
        st.session_state.pop("company_selected", None)
        st.rerun()
    st.markdown(f"## {config['name']} preparation")
    st.write(config["description"])
    metrics = st.columns(4)
    progress = get_company_progress(user_id, config["name"])
    metrics[0].metric("Aptitude", f"{progress['aptitude']['attempts']} attempted")
    metrics[1].metric("Technical", f"{progress['technical']['attempts']} attempted")
    metrics[2].metric("Coding", f"{progress['coding_attempts']} saved")
    metrics[3].metric("Accuracy", f"{progress['accuracy']}%")
    tabs = st.tabs(["Aptitude", "Technical", "Coding", "Mock Test", "Insights"])
    with tabs[0]:
        _display_mcq_practice(user_id, config["slug"], "aptitude")
    with tabs[1]:
        _display_mcq_practice(user_id, config["slug"], "technical")
    with tabs[2]:
        display_coding_practice(user_id, config["slug"])
    with tabs[3]:
        display_mock_test(user_id, config["slug"])
    with tabs[4]:
        _show_analytics(user_id, config["name"])
