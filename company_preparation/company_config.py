"""Editable configuration for company-oriented preparation practice.

The sections below are AptiVerse practice categories based on commonly
practised placement topics. They are not claims about official hiring exams.
"""

from copy import deepcopy


DIFFICULTY_LEVELS = ("easy", "medium", "hard")
CATEGORIES = ("aptitude", "technical", "coding")
CATEGORY_LABELS = {
    "aptitude": "Aptitude",
    "technical": "Technical",
    "coding": "Coding",
}

COMPANIES = {
    "tcs": {
        "slug": "tcs",
        "name": "TCS",
        "description": "Practise quantitative, reasoning, verbal, technical, and programming fundamentals.",
        "aptitude_sections": [
            "Numerical Ability",
            "Verbal Ability",
            "Reasoning Ability",
            "Advanced Quantitative and Reasoning",
        ],
        "technical_sections": [
            "Programming Logic",
            "Pseudocode",
            "Operating Systems",
            "DBMS",
            "Computer Networks",
            "Object-Oriented Programming",
            "SQL",
        ],
        "coding_sections": [
            "Arrays", "Strings", "Searching", "Sorting", "Mathematics", "Problem Solving"
        ],
        "difficulty_levels": list(DIFFICULTY_LEVELS),
        "preparation_structure": [
            {"step": 1, "category": "aptitude", "focus": "Build speed in numerical, verbal, and reasoning practice."},
            {"step": 2, "category": "technical", "focus": "Review programming logic, pseudocode, and core CS subjects."},
            {"step": 3, "category": "coding", "focus": "Practise arrays, strings, searching, sorting, and problem solving."},
            {"step": 4, "category": "mock_test", "focus": "Review weak areas with a timed AptiVerse simulation."},
        ],
    },
    "infosys": {
        "slug": "infosys",
        "name": "Infosys",
        "description": "Prepare with mathematical ability, logical reasoning, verbal practice, and coding fundamentals.",
        "aptitude_sections": [
            "Mathematical Ability", "Logical Reasoning", "Verbal Ability"
        ],
        "technical_sections": [
            "Pseudocode",
            "Programming Fundamentals",
            "Operating Systems",
            "DBMS",
            "Computer Networks",
            "Object-Oriented Programming",
            "SQL",
        ],
        "coding_sections": [
            "Arrays", "Strings", "Recursion", "Algorithms", "Problem Solving"
        ],
        "difficulty_levels": list(DIFFICULTY_LEVELS),
        "preparation_structure": [
            {"step": 1, "category": "aptitude", "focus": "Practise mathematical, logical, and verbal questions."},
            {"step": 2, "category": "technical", "focus": "Strengthen pseudocode and core programming concepts."},
            {"step": 3, "category": "coding", "focus": "Solve array, string, recursion, and algorithm problems."},
            {"step": 4, "category": "mock_test", "focus": "Review weak areas with a timed AptiVerse simulation."},
        ],
    },
    "accenture": {
        "slug": "accenture",
        "name": "Accenture",
        "description": "Work through numerical, cognitive, English, technical, and programming practice categories.",
        "aptitude_sections": [
            "Numerical Ability", "Logical Reasoning", "Cognitive Ability", "English"
        ],
        "technical_sections": [
            "Technical MCQs",
            "Programming Fundamentals",
            "Pseudocode",
            "Operating Systems",
            "DBMS",
            "Computer Networks",
            "SQL",
        ],
        "coding_sections": [
            "Arrays", "Strings", "Mathematics", "Algorithms", "Problem Solving"
        ],
        "difficulty_levels": list(DIFFICULTY_LEVELS),
        "preparation_structure": [
            {"step": 1, "category": "aptitude", "focus": "Practise numerical, cognitive, reasoning, and English questions."},
            {"step": 2, "category": "technical", "focus": "Review technical MCQs, pseudocode, and core CS subjects."},
            {"step": 3, "category": "coding", "focus": "Solve array, string, mathematics, and algorithm problems."},
            {"step": 4, "category": "mock_test", "focus": "Review weak areas with a timed AptiVerse simulation."},
        ],
    },
    "wipro": {
        "slug": "wipro",
        "name": "Wipro",
        "description": "Build quantitative, logical, verbal, technical, and coding skills through focused practice.",
        "aptitude_sections": [
            "Quantitative Aptitude", "Logical Reasoning", "Verbal Ability", "Written Communication"
        ],
        "technical_sections": [
            "Programming",
            "Operating Systems",
            "DBMS",
            "Computer Networks",
            "Object-Oriented Programming",
            "SQL",
        ],
        "coding_sections": [
            "Arrays", "Strings", "Number Problems", "Searching", "Sorting"
        ],
        "difficulty_levels": list(DIFFICULTY_LEVELS),
        "preparation_structure": [
            {"step": 1, "category": "aptitude", "focus": "Practise quantitative, logical, verbal, and communication skills."},
            {"step": 2, "category": "technical", "focus": "Review programming and core computer science subjects."},
            {"step": 3, "category": "coding", "focus": "Solve array, string, number, searching, and sorting problems."},
            {"step": 4, "category": "mock_test", "focus": "Review weak areas with a timed AptiVerse simulation."},
        ],
    },
    "cognizant": {
        "slug": "cognizant",
        "name": "Cognizant",
        "description": "Practise quantitative aptitude, analytical reasoning, English, technical concepts, and problem solving.",
        "aptitude_sections": [
            "Quantitative Aptitude", "Analytical Reasoning", "English"
        ],
        "technical_sections": [
            "Operating Systems",
            "DBMS",
            "Computer Networks",
            "Object-Oriented Programming",
            "SQL",
            "Programming Fundamentals",
        ],
        "coding_sections": [
            "Arrays", "Strings", "Algorithms", "SQL", "Problem Solving"
        ],
        "difficulty_levels": list(DIFFICULTY_LEVELS),
        "preparation_structure": [
            {"step": 1, "category": "aptitude", "focus": "Practise quantitative, analytical reasoning, and English questions."},
            {"step": 2, "category": "technical", "focus": "Review operating systems, databases, networks, OOP, and SQL."},
            {"step": 3, "category": "coding", "focus": "Solve array, string, algorithm, SQL, and problem-solving tasks."},
            {"step": 4, "category": "mock_test", "focus": "Review weak areas with a timed AptiVerse simulation."},
        ],
    },
}


def list_companies():
    """Return company configurations in display order."""
    return [deepcopy(config) for config in COMPANIES.values()]


def get_company_config(company):
    """Return a copy of a company configuration by slug or display name."""
    normalized = str(company).strip().casefold()
    for slug, config in COMPANIES.items():
        if normalized in {slug.casefold(), config["name"].casefold()}:
            return deepcopy(config)
    raise KeyError(f"Unknown company: {company}")
