"""Timed, student-specific placement test experience."""

import html
import json
import random
import time
from pathlib import Path

from localization import st, localize_question

from database.placement import (
    create_placement_attempt,
    get_active_placement_attempt,
    get_latest_placement_attempt,
    save_placement_answers,
    submit_placement_attempt,
)


QUESTION_FILES = {
    1: Path(__file__).parent / "question_bank" / "placement_questions.json",
    2: Path(__file__).parent / "question_bank" / "placement_questions_test2.json",
}
TEST_DURATION_SECONDS = 60 * 60


def load_placement_questions(test_number=1):
    question_file_path = QUESTION_FILES.get(int(test_number))
    if question_file_path is None:
        raise ValueError("Placement test number must be 1 or 2.")
    with question_file_path.open("r", encoding="utf-8") as question_file:
        questions = json.load(question_file)
    if len(questions) != 40:
        raise ValueError(f"The placement test requires 40 questions; found {len(questions)}.")
    return questions


def _attach_current_translations(questions, test_number=1):
    """Show new translations in saved attempts without changing their scoring snapshot."""
    current_by_id = {
        str(question["id"]): question
        for question in load_placement_questions(test_number)
    }
    translated = []
    for saved_question in questions:
        question = dict(saved_question)
        current = current_by_id.get(str(question.get("id")), {})
        for field, value in current.items():
            if field.endswith(("_kn", "_hi")):
                question[field] = value
        translated.append(question)
    return translated


@st.fragment(run_every="1s")
def _render_countdown(user_id, attempt_id, started_at):
    remaining = max(0, int(started_at + TEST_DURATION_SECONDS - time.time()))
    hours, remainder = divmod(remaining, 3600)
    minutes, seconds = divmod(remainder, 60)
    timer_class = "placement-timer urgent" if remaining <= 300 else "placement-timer"
    st.markdown(
        f"""
        <div class="{timer_class}" role="timer" aria-label="Time remaining {hours} hours {minutes} minutes {seconds} seconds">
          <span>TIME LEFT</span><strong>{hours:02d}:{minutes:02d}:{seconds:02d}</strong>
        </div>
        """,
        unsafe_allow_html=True,
    )
    if remaining <= 0:
        submit_placement_attempt(user_id, attempt_id)
        st.session_state.placement_current_index = 0
        st.rerun()


def _render_test_intro(user_id, test_number=1):
    st.markdown(f"## Placement Test {test_number}")
    st.markdown(
        """
        <div class="placement-intro">
          <div class="placement-kicker">PLACEMENT READINESS · FULL-LENGTH MOCK TEST</div>
          <h2>Make this hour count.</h2>
          <p>Answer all 40 questions across aptitude and technical topics. Your answers are saved as you go, so you can move between questions and return to any you want to review before submitting.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    metrics = st.columns(3)
    metrics[0].metric("Questions", "40")
    metrics[1].metric("Time limit", "60 minutes")
    metrics[2].metric("Format", "Multiple choice")
    st.caption("The timer begins only after you select Start Test. The test submits automatically when time runs out.")
    if st.button(
        f"Start Test {test_number}",
        type="primary",
        use_container_width=True,
        key=f"placement_start_test_{test_number}",
    ):
        questions = load_placement_questions(test_number)
        random.shuffle(questions)
        create_placement_attempt(user_id, questions, test_number=test_number)
        st.session_state.placement_current_index = 0
        st.rerun()


def _render_active_test(user_id, attempt):
    test_number = attempt.get("test_number", 1)
    questions = _attach_current_translations(attempt["questions"], test_number)
    answers = attempt["answers"]
    attempt_id = attempt["id"]
    total = len(questions)
    current_index = min(
        max(int(st.session_state.get("placement_current_index", 0)), 0),
        total - 1,
    )
    st.session_state.placement_current_index = current_index
    question = questions[current_index]
    display_question = localize_question(question)
    question_key = str(question["id"])

    header, timer_column = st.columns([0.73, 0.27], vertical_alignment="center")
    with header:
        st.markdown(f"## Placement Test {test_number}")
        st.caption("Your answers are saved automatically. You can revisit questions before submitting.")
    with timer_column:
        _render_countdown(user_id, attempt_id, attempt["started_at"])

    deadline = attempt["started_at"] + TEST_DURATION_SECONDS
    if time.time() >= deadline:
        submitted = submit_placement_attempt(user_id, attempt_id)
        if submitted:
            st.rerun()
        return

    answered_count = len(answers)
    st.progress(
        (current_index + 1) / total,
        text=f"Question {current_index + 1} of {total} · {answered_count} answered",
    )

    question_column, palette_column = st.columns([0.72, 0.28], gap="large")
    with question_column:
        with st.container(border=True):
            st.markdown(
                f"<div class='placement-question-kicker'>QUESTION {current_index + 1:02d} <span>{html.escape(str(question['topic']))} · {html.escape(str(question['difficulty']))}</span></div>",
                unsafe_allow_html=True,
            )
            st.markdown(f"### {display_question['question']}")
            answer_widget_key = f"placement_{attempt_id}_{question_key}"
            saved_answer = answers.get(question_key)
            if saved_answer is not None and answer_widget_key not in st.session_state:
                st.session_state[answer_widget_key] = saved_answer
            selected_answer = st.radio(
                "Choose one answer",
                question["options"],
                index=None,
                key=answer_widget_key,
                format_func=lambda choice: display_question.get("_option_labels", {}).get(choice, choice),
            )
            if selected_answer is not None and answers.get(question_key) != selected_answer:
                answers[question_key] = selected_answer
                save_placement_answers(user_id, attempt_id, answers)

        previous_col, next_col = st.columns(2)
        with previous_col:
            if st.button(
                "← Previous",
                disabled=current_index == 0,
                use_container_width=True,
                key=f"placement_previous_{attempt_id}",
            ):
                st.session_state.placement_current_index = current_index - 1
                st.rerun()
        with next_col:
            if st.button(
                "Next →",
                disabled=current_index == total - 1,
                use_container_width=True,
                key=f"placement_next_{attempt_id}",
            ):
                st.session_state.placement_current_index = current_index + 1
                st.rerun()

        unanswered = total - len(answers)
        if unanswered:
            st.caption(f"{unanswered} question{'s' if unanswered != 1 else ''} unanswered. Unanswered questions count as incorrect.")
        if st.button(
            "Submit Test",
            type="primary",
            use_container_width=True,
            key=f"placement_submit_{attempt_id}",
        ):
            submit_placement_attempt(user_id, attempt_id)
            st.session_state.placement_current_index = 0
            st.rerun()

    with palette_column:
        with st.container(border=True, key="placement_question_palette"):
            st.markdown("### Questions")
            st.caption("Select a number to jump")
            palette_columns = st.columns(4)
            for index, item in enumerate(questions):
                item_answered = str(item["id"]) in answers
                if index == current_index:
                    label = f"›{index + 1:02d}"
                    button_type = "primary"
                elif item_answered:
                    label = f"✓{index + 1:02d}"
                    button_type = "secondary"
                else:
                    label = f"{index + 1:02d}"
                    button_type = "secondary"
                with palette_columns[index % len(palette_columns)]:
                    if st.button(
                        label,
                        type=button_type,
                        use_container_width=True,
                        key=f"placement_jump_{attempt_id}_{index}",
                    ):
                        st.session_state.placement_current_index = index
                        st.rerun()


def _render_result(attempt):
    test_number = attempt.get("test_number", 1)
    questions = _attach_current_translations(attempt["questions"], test_number)
    answers = attempt["answers"]
    total = len(questions)
    score = int(attempt["score"] or 0)
    incorrect = sum(
        1 for question in questions
        if str(question["id"]) in answers
        and answers[str(question["id"])].strip().casefold()
        != question["correct_answer"].strip().casefold()
    )
    unanswered = total - score - incorrect
    percentage = score / total * 100 if total else 0

    st.markdown(f"## Placement Test {test_number} Result")
    st.markdown(
        f"<div class='placement-result-banner'><span>YOUR SCORE</span><strong>{score}<small> / {total}</small></strong><span>{percentage:.1f}% accuracy</span></div>",
        unsafe_allow_html=True,
    )
    result_cols = st.columns(3)
    result_cols[0].metric("Correct", score)
    result_cols[1].metric("Incorrect", incorrect)
    result_cols[2].metric("Unanswered", unanswered)
    st.markdown("### Answer review")
    st.caption("Open each question to compare your response with the correct answer and explanation.")

    for index, question in enumerate(questions):
        display_question = localize_question(question)
        answer = answers.get(str(question["id"]))
        correct_answer = question["correct_answer"]
        is_correct = (
            answer is not None
            and answer.strip().casefold() == correct_answer.strip().casefold()
        )
        status = "Correct" if is_correct else "Incorrect" if answer is not None else "Unanswered"
        with st.expander(f"Q{index + 1:02d} · {status} · {question['topic']}"):
            st.markdown(f"**{display_question['question']}**")
            student_text = (
                display_question.get("_option_labels", {}).get(answer, answer)
                if answer is not None else "No answer selected"
            )
            st.write(f"Your answer: {student_text}")
            st.write(f"Correct answer: {display_question.get('_display_answer', correct_answer)}")
            if display_question.get("explanation"):
                st.info(display_question["explanation"])

    if st.button(
        f"Retake Test {test_number}",
        type="primary",
        key=f"placement_retake_{attempt['id']}",
    ):
        questions = load_placement_questions(test_number)
        random.shuffle(questions)
        create_placement_attempt(
            attempt["user_id"], questions, test_number=test_number
        )
        st.session_state.placement_current_index = 0
        st.rerun()


def display_placement_test(user_id):
    st.markdown("""
    <style>
      .placement-intro { padding:26px 30px; margin:8px 0 20px; border:1px solid rgba(173,158,255,.26); border-radius:22px; background:radial-gradient(circle at 85% 15%,rgba(131,103,246,.19),transparent 30%),linear-gradient(120deg,#171E36,#162C45); }
      .placement-kicker { color:#B7A8FF; font-size:10px; font-weight:850; letter-spacing:1.8px; }
      .placement-intro h2 { color:#F6F4FF; margin:9px 0; font-size:29px; }
      .placement-intro p { color:#B8C1D7; max-width:760px; line-height:1.65; margin-bottom:0; }
      .placement-timer { padding:10px 14px; border:1px solid rgba(153,139,232,.3); border-radius:14px; background:#171F35; text-align:center; }
      .placement-timer span { display:block; color:#AEB9D5; font-size:9px; font-weight:850; letter-spacing:1.5px; }
      .placement-timer strong { display:block; color:#F5F2FF; font-size:23px; font-variant-numeric:tabular-nums; letter-spacing:1px; }
      .placement-timer.urgent { border-color:rgba(255,145,145,.55); background:rgba(113,37,54,.32); }
      .placement-timer.urgent strong { color:#FFC2C2; }
      .placement-question-kicker { color:#B7A8FF; font-size:10px; font-weight:850; letter-spacing:1.4px; margin-bottom:12px; }
      .placement-question-kicker span { float:right; color:#AEB9D5; letter-spacing:.3px; }
      .st-key-placement_question_palette .stButton > button { min-width:0; min-height:42px; padding:0 3px !important; white-space:nowrap; font-size:12px; }
      .st-key-placement_question_palette .stButton > button p { white-space:nowrap; line-height:1; margin:0; }
      .placement-result-banner { display:flex; align-items:center; gap:20px; flex-wrap:wrap; padding:23px 26px; margin:12px 0 16px; border:1px solid rgba(173,158,255,.3); border-radius:20px; background:linear-gradient(120deg,#1B2440,#202047 58%,#17314A); }
      .placement-result-banner span { color:#B8C1D7; font-size:12px; font-weight:750; }
      .placement-result-banner strong { color:#F7F4FF; font-size:38px; }
      .placement-result-banner small { color:#B8C1D7; font-size:17px; }
      @media(max-width:700px) { .placement-intro { padding:22px; } .placement-intro h2 { font-size:24px; } .placement-timer strong { font-size:19px; } }
    </style>
    """, unsafe_allow_html=True)

    active = get_active_placement_attempt(user_id)
    if active:
        if time.time() >= active["started_at"] + TEST_DURATION_SECONDS:
            active = submit_placement_attempt(user_id, active["id"])
            _render_result(active)
            return
        _render_active_test(user_id, active)
        return

    test_one = get_latest_placement_attempt(user_id, test_number=1)
    test_two = get_latest_placement_attempt(user_id, test_number=2)

    if test_one is None:
        _render_test_intro(user_id, test_number=1)
        return

    if test_two is None:
        _render_result(test_one)
        st.divider()
        st.markdown("### Test 2")
        st.write(
            "Test 2 is unlocked because you submitted Test 1. "
            "It contains a separate set of 40 questions and has its own 60-minute timer and result."
        )
        if st.button(
            "Start Test 2",
            type="primary",
            use_container_width=True,
            key="placement_start_test_2_unlocked",
        ):
            questions = load_placement_questions(test_number=2)
            random.shuffle(questions)
            attempt_id = create_placement_attempt(
                user_id, questions, test_number=2
            )
            if attempt_id is not None:
                st.session_state.placement_current_index = 0
                st.rerun()
            st.warning("Submit Test 1 before starting Test 2.")
        return

    selected_result = st.radio(
        "Select placement test result",
        ["Test 1", "Test 2"],
        index=1,
        horizontal=True,
        key="placement_result_test_selector",
    )
    _render_result(test_one if selected_result == "Test 1" else test_two)
