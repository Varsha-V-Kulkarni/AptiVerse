import json
import random

from pathlib import Path

from database.database import (
    save_attempt,
    get_topic_performance
)


BASE_DIR = Path(__file__).parent
QUESTION_FILE = BASE_DIR / "questions.json"


# 1. Load questions
def load_questions():

    with open(QUESTION_FILE, "r", encoding="utf-8") as file:
        return json.load(file)


# 2. Select a question
def get_question(topic, difficulty, attempted_ids=None):

    questions = load_questions()

    if attempted_ids is None:
        attempted_ids = []

    available = [
        q for q in questions
        if q["topic"].lower() == topic.lower()
        and q["difficulty"].lower() == difficulty.lower()
        and q["id"] not in attempted_ids
    ]

    if not available:
        return None

    return random.choice(available)


# 3. Check answer
def check_answer(question, student_answer):

    return (
        student_answer.strip().lower()
        == question["answer"].strip().lower()
    )


# 4. Record complete attempt in SQLite
def record_attempt(
    user_id,
    question,
    student_answer,
    time_taken
):

    is_correct = check_answer(
        question,
        student_answer
    )

    save_attempt(
        user_id=user_id,
        question_id=question["id"],
        topic=question["topic"],
        difficulty=question["difficulty"],
        student_answer=student_answer,
        correct=is_correct,
        time_taken=time_taken,

        # New fields: save complete question details
        question_text=question.get("question"),
        options=question.get("options"),
        correct_answer=question.get("answer"),
        explanation=question.get("explanation")
    )

    return is_correct


# 5. Get student-specific performance
def get_student_performance(user_id, topic):

    return get_topic_performance(
        user_id,
        topic
    )


# 6. Get all attempts for one student
def get_student_history(user_id):

    from database.database import get_student_attempts

    return get_student_attempts(user_id)


if __name__ == "__main__":

    print("Question Engine connected to SQLite!")