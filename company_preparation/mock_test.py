"""Timed mixed company practice simulation (MCQs plus unscored coding prompts)."""
from datetime import date
import time

import streamlit as st

from .company_config import get_company_config
from .company_database import claim_company_xp, save_coding_attempt, save_mcq_attempt, save_mock_result
from .company_engine import filter_questions, score_answers, select_random_questions


def _countdown(started_at):
    remaining = max(0, 600 - int(time.time() - started_at))
    st.caption(f"Time remaining: {remaining // 60:02d}:{remaining % 60:02d}")
    if remaining == 0:
        st.warning("The time limit has passed. Submit to view your results.")


if hasattr(st, "fragment"):
    _render_countdown = st.fragment(run_every="1s")(_countdown)
else:
    _render_countdown = _countdown


def _complete_mock_test(user_id, config, session):
    questions = session["mcqs"]
    elapsed = max(0, int(time.time() - session["started_at"]))
    result = score_answers(questions, session["answers"])
    aptitude_correct = sum(q["category"] == "aptitude" and str(session["answers"].get(q["id"]) or "").strip().casefold() == q["correct_answer"].casefold() for q in questions)
    technical_correct = result["correct"] - aptitude_correct
    for question in questions:
        save_mcq_attempt(user_id, config["name"], question,
                         session["answers"].get(question["id"]), elapsed / max(1, len(questions)))
    for question in session["coding"]:
        code = session["codes"].get(question["id"], "")
        if code.strip():
            save_coding_attempt(user_id, config["name"], question["id"], "Unspecified", code)
    save_mock_result(user_id, config["name"], result["total"], result["correct"], elapsed)
    result.update({"aptitude_correct": aptitude_correct, "technical_correct": technical_correct,
                   "coding_saved": sum(bool(x.strip()) for x in session["codes"].values()),
                   "time_taken": elapsed})
    session["result"] = result
    session["completed"] = True
    if claim_company_xp(user_id, f"mock:{config['slug']}:{date.today().isoformat()}", 50):
        st.toast("+50 XP · First company mock test completed today")


def display_mock_test(user_id, company):
    config = get_company_config(company)
    st.markdown("#### AptiVerse practice simulation")
    st.caption("Not an official company paper. This timed set mixes aptitude and technical MCQs with coding prompts. Coding is practice-only and does not affect the numeric score.")
    state_key = f"company_mock_{user_id}_{company}"
    if st.button("Start 10-minute mock test", type="primary", key=f"{company}_mock_start"):
        aptitude = select_random_questions(company, "aptitude", 4)
        technical = select_random_questions(company, "technical", 4)
        coding = select_random_questions(company, "coding", 2)
        if len(aptitude) < 4 or len(technical) < 4 or len(coding) < 2:
            st.error("There are not enough questions to start this mock test.")
            return
        st.session_state[state_key] = {
            "mcqs": aptitude + technical, "coding": coding, "answers": {},
            "codes": {}, "started_at": time.time(), "completed": False,
            "attempt_id": f"{time.time_ns()}",
        }
    session = st.session_state.get(state_key)
    if not session:
        st.info("Start a timed simulation when you are ready.")
        return
    if session["completed"]:
        result = session["result"]
        st.success(f"Mock submitted · {result['correct']}/{result['total']} MCQs · {result['accuracy']}% accuracy · {result['time_taken']} sec")
        st.caption(f"Aptitude: {result['aptitude_correct']}/4 · Technical: {result['technical_correct']}/4 · Coding prompts saved: {result['coding_saved']}/2")
        for n, q in enumerate(session["mcqs"], 1):
            answer = session["answers"].get(q["id"])
            correct = str(answer or "").strip().casefold() == q["correct_answer"].strip().casefold()
            with st.expander(f"{n}. {'Correct' if correct else 'Review'} · {q['topic']}"):
                st.write(q["question"])
                st.write(f"Your answer: {answer or 'Not answered'}")
                st.write(f"Correct answer: {q['correct_answer']}")
                st.write(q["explanation"])
        return

    elapsed = int(time.time() - session["started_at"])
    remaining = max(0, 600 - elapsed)
    _render_countdown(session["started_at"])
    if remaining == 0:
        st.info("Time is up. Your answers are locked; submit to view your results.")
        if st.button("Submit timed mock", type="primary", key=f"{state_key}_timed_submit"):
            _complete_mock_test(user_id, config, session)
            st.rerun()
        return
    st.progress(min(1.0, elapsed / 600), text="10 minute AptiVerse simulation")
    for n, q in enumerate(session["mcqs"], 1):
        st.markdown(f"**{n}. {q['topic']} · {q['difficulty'].title()}**")
        st.write(q["question"])
        answer = st.radio("Select an answer", q["options"], index=q["options"].index(session["answers"][q["id"]]) if session["answers"].get(q["id"]) in q["options"] else None,
                          key=f"{state_key}_{session['attempt_id']}_{q['id']}_answer", label_visibility="collapsed")
        if answer is not None:
            session["answers"][q["id"]] = answer
        st.divider()
    st.markdown("**Coding prompts · self-review, not scored**")
    for q in session["coding"]:
        st.markdown(f"##### {q['subtopic']}")
        st.write(q["question"])
        st.code(f"Input: {q['input_format']}\nOutput: {q['output_format']}\nConstraints: {', '.join(q['constraints'])}")
        code = st.text_area("Your approach / code", key=f"{state_key}_{q['id']}_code", height=130)
        if code.strip():
            session["codes"][q["id"]] = code
        else:
            session["codes"].pop(q["id"], None)
    if st.button("Submit mock test", type="primary", key=f"{state_key}_submit"):
        _complete_mock_test(user_id, config, session)
        st.rerun()
