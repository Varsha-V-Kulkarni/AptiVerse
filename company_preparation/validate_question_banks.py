"""Validate all company JSON banks and their answer/key consistency."""
import json
from pathlib import Path

from .company_config import CATEGORIES, COMPANIES, DIFFICULTY_LEVELS


BANK_DIR = Path(__file__).resolve().parent / "question_banks"


def validate_bank(path):
    errors = []
    try:
        questions = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [f"{path.name}: cannot read valid JSON ({exc})"]
    if not isinstance(questions, list):
        return [f"{path.name}: top level must be a JSON list"]
    seen_ids = set()
    seen_questions = set()
    for index, q in enumerate(questions, 1):
        label = f"{path.name} item {index}"
        if not isinstance(q, dict):
            errors.append(f"{label}: item must be an object")
            continue
        qid = q.get("id")
        if not qid or qid in seen_ids:
            errors.append(f"{label}: missing or duplicate id {qid!r}")
        seen_ids.add(qid)
        category = q.get("category")
        if category not in CATEGORIES:
            errors.append(f"{label}: invalid category {category!r}")
        if q.get("difficulty") not in DIFFICULTY_LEVELS:
            errors.append(f"{label}: invalid difficulty {q.get('difficulty')!r}")
        if not q.get("question", "").strip():
            errors.append(f"{label}: question is empty")
        normalized = " ".join(q.get("question", "").casefold().split())
        if normalized in seen_questions:
            errors.append(f"{label}: duplicate question text in this bank")
        seen_questions.add(normalized)
        if not q.get("explanation", "").strip():
            errors.append(f"{label}: explanation is empty")
        if category in {"aptitude", "technical"}:
            options = q.get("options")
            if not isinstance(options, list) or len(options) != 4 or any(not str(x).strip() for x in options):
                errors.append(f"{label}: MCQ must have four non-empty options")
            elif q.get("correct_answer") not in options:
                errors.append(f"{label}: answer must exactly match an option")
            if q.get("question_type") != "mcq":
                errors.append(f"{label}: aptitude/technical items must be MCQs")
        if category == "coding":
            samples = q.get("sample_test_cases")
            if q.get("question_type") != "coding" or not q.get("input_format") or not q.get("output_format"):
                errors.append(f"{label}: coding problem needs type and input/output formats")
            if not isinstance(samples, list) or not samples or any(not c.get("input") or not c.get("output") for c in samples):
                errors.append(f"{label}: coding problem needs valid sample cases")
            if q.get("hidden_test_cases") != []:
                errors.append(f"{label}: hidden tests must not be exposed in the public bank")
    return errors


def validate_all():
    errors = []
    for company in COMPANIES:
        path = BANK_DIR / f"{company}.json"
        if not path.exists():
            errors.append(f"Missing bank: {path.name}")
            continue
        errors.extend(validate_bank(path))
        if path.exists():
            questions = json.loads(path.read_text(encoding="utf-8"))
            counts = {category: sum(q.get("category") == category for q in questions) for category in CATEGORIES}
            if counts != {"aptitude": 30, "technical": 30, "coding": 10}:
                errors.append(f"{path.name}: expected 30 aptitude, 30 technical, 10 coding; found {counts}")
    if errors:
        raise ValueError("\n".join(errors))
    return True


if __name__ == "__main__":
    validate_all()
    print("All five company question banks passed validation.")
