"""Question loading, selection, answer checking, and scoring."""
import json
import random
from pathlib import Path

from .company_config import CATEGORIES, DIFFICULTY_LEVELS, get_company_config


BANK_DIR = Path(__file__).resolve().parent / "question_banks"


def load_company_questions(company):
    config = get_company_config(company)
    path = BANK_DIR / f"{config['slug']}.json"
    try:
        with path.open(encoding="utf-8") as source:
            questions = json.load(source)
    except FileNotFoundError as exc:
        raise ValueError(f"Question bank for {config['name']} has not been created yet.") from exc
    if not isinstance(questions, list):
        raise ValueError(f"Question bank for {config['name']} must contain a JSON list.")
    return [q for q in questions if q.get("is_active", True)]


def filter_questions(company, category=None, topic=None, difficulty=None):
    if category and category not in CATEGORIES:
        raise ValueError(f"Unknown practice category: {category}")
    if difficulty and difficulty.casefold() not in DIFFICULTY_LEVELS:
        raise ValueError(f"Unknown difficulty: {difficulty}")
    questions = load_company_questions(company)
    if category:
        questions = [q for q in questions if q.get("category") == category]
    if topic:
        questions = [q for q in questions if q.get("topic") == topic]
    if difficulty:
        questions = [q for q in questions if q.get("difficulty", "").casefold() == difficulty.casefold()]
    return questions


def list_topics(company, category):
    return sorted({q["topic"] for q in filter_questions(company, category=category) if q.get("topic")})


def select_random_questions(company, category, count, topic=None, difficulty=None, used_ids=None, rng=None):
    used_ids = set(used_ids or ())
    pool = [q for q in filter_questions(company, category, topic, difficulty) if q["id"] not in used_ids]
    if not pool:
        return []
    chooser = rng or random
    return chooser.sample(pool, k=min(max(0, int(count)), len(pool)))


def check_mcq_answer(question, answer):
    return str(answer or "").strip().casefold() == str(question.get("correct_answer", "")).strip().casefold()


def score_answers(questions, answers):
    correct = sum(check_mcq_answer(q, answers.get(q["id"])) for q in questions)
    total = len(questions)
    return {
        "total": total,
        "correct": correct,
        "incorrect": total - correct,
        "score": correct,
        "accuracy": round(100 * correct / total, 1) if total else 0.0,
    }
