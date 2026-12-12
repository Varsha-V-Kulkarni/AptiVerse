"""Build the initial company practice banks from AptiVerse's existing items.

The company banks are independent JSON snapshots. Aptitude items are assigned
without overlap between companies; core technical items are shared as common
foundational practice. Coding tasks are common practice exercises, not official
company questions.
"""
import json
from pathlib import Path

from .company_config import COMPANIES


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "question_bank" / "questions.json"
OUTPUT = Path(__file__).resolve().parent / "question_banks"


CODING_PROBLEMS = [
    ("Arrays", "Second Largest Distinct Value", "Find the second-largest distinct value in an integer array. Print -1 if it does not exist.", "N followed by N integers.", "The second-largest distinct integer, or -1.", ["2 <= N <= 100000"], [("5\n10 5 20 20 8", "10"), ("3\n4 4 4", "-1")], "Track the largest and second-largest distinct values in one pass."),
    ("Strings", "Reverse Word Order", "Reverse the order of words in a line while preserving each word's spelling.", "A line containing space-separated words.", "The words in reverse order, separated by one space.", ["1 <= line length <= 100000"], [("aptitude builds skill", "skill builds aptitude"), ("hello", "hello")], "Split the line into words and join the reversed list."),
    ("Arrays", "Rotate Right", "Rotate an integer array right by K positions. K may be larger than the array length.", "N K followed by N integers.", "The rotated array on one line.", ["1 <= N <= 100000", "0 <= K <= 10^9"], [("5 2\n1 2 3 4 5", "4 5 1 2 3"), ("3 4\n7 8 9", "9 7 8")], "Reduce K modulo N, then use slicing or reverse segments."),
    ("Strings", "Check Anagram", "Determine whether two lowercase strings are anagrams of each other.", "Two lowercase strings, one per line.", "YES if they are anagrams; otherwise NO.", ["1 <= each string length <= 100000"], [("listen\nsilent", "YES"), ("aptitude\nattitude", "NO")], "Compare character-frequency counts for both strings."),
    ("Mathematics", "GCD and LCM", "Given two positive integers, print their greatest common divisor and least common multiple.", "Two positive integers A and B.", "GCD and LCM separated by a space.", ["1 <= A, B <= 10^12"], [("12 18", "6 36"), ("7 9", "1 63")], "Use Euclid's algorithm; LCM is A / GCD(A,B) * B."),
    ("Arrays", "Missing Number", "An array contains distinct integers from 1 through N with one value missing. Find it.", "N followed by N-1 distinct integers.", "The missing integer.", ["2 <= N <= 1000000"], [("5\n1 2 4 5", "3"), ("4\n4 1 2", "3")], "Subtract the array sum from N*(N+1)/2."),
    ("Problem Solving", "Maximum Subarray Sum", "Find the largest sum of any non-empty contiguous subarray.", "N followed by N integers.", "The maximum contiguous subarray sum.", ["1 <= N <= 200000"], [("5\n-2 1 -3 4 -1", "4"), ("3\n-5 -2 -8", "-2")], "Use Kadane's algorithm while keeping a non-empty running sum."),
    ("Strings", "First Non-Repeating Character", "Print the first character that appears exactly once, or # if none exists.", "A lowercase string.", "The first non-repeating character or #.", ["1 <= string length <= 100000"], [("swiss", "w"), ("aabb", "#")], "Count characters, then scan the string from left to right."),
    ("Searching", "Binary Search Position", "Given a sorted array and target X, print its zero-based index or -1 if absent.", "N X followed by N sorted integers.", "The first zero-based index of X, or -1.", ["1 <= N <= 200000"], [("5 7\n1 3 7 9 11", "2"), ("3 4\n1 2 3", "-1")], "Use lower-bound binary search to find the first matching position."),
    ("Mathematics", "Integer Palindrome", "Determine whether a non-negative integer reads the same forward and backward.", "A non-negative integer N.", "YES if N is a palindrome; otherwise NO.", ["0 <= N <= 2^31-1"], [("1221", "YES"), ("120", "NO")], "Reverse the digits or compare the string with its reverse."),
]


def _adapt_mcq(source, company, category, index, section):
    topic = source.get("topic", "Practice")
    return {
        "id": f"{company.upper()}_{'APT' if category == 'aptitude' else 'TECH'}_{index:03d}",
        "companies": [COMPANIES[company]["name"]],
        "category": category,
        "section": section,
        "topic": topic,
        "subtopic": topic,
        "difficulty": source["difficulty"].lower(),
        "question_type": "mcq",
        "question": source["question"],
        "options": source["options"],
        "correct_answer": source["answer"],
        "explanation": source.get("explanation") or "Review the selected concept and verify the result.",
        "time_limit": 60,
        "marks": 1,
        "tags": [topic.casefold().replace(" ", "_")],
        "is_active": True,
    }


def _aptitude_section(topic, sections):
    topic = topic.casefold()
    if "verbal" in topic:
        terms = ("verbal", "english", "communication")
    elif "reason" in topic or "logic" in topic:
        terms = ("reason", "logical", "analytical")
    else:
        terms = ("numerical", "mathematical", "quantitative", "cognitive")
    return next((section for section in sections if any(term in section.casefold() for term in terms)), sections[0])


def _technical_section(source, sections):
    text = (source.get("question", "") + " " + source.get("topic", "")).casefold()
    if "sql" in text or "join" in text or "query" in text:
        terms = ("sql",)
    elif "dbms" in text or "database" in text or "normal form" in text or "acid" in text or "transaction" in text:
        terms = ("dbms",)
    elif "network" in text or "protocol" in text or "tcp" in text or "ip " in text or "subnet" in text:
        terms = ("network", "cn")
    elif "operating system" in text or "deadlock" in text or "page replacement" in text or "semaphore" in text:
        terms = ("operating systems", "programming")
    elif "oop" in text or "inherit" in text or "method" in text or "abstraction" in text:
        terms = ("object-oriented", "oop", "programming")
    else:
        terms = ("programming", "pseudocode", "technical mcqs")
    return next((section for section in sections if any(term in section.casefold() for term in terms)), sections[0])


def _coding_item(company, index, problem):
    topic, title, statement, input_format, output_format, constraints, samples, explanation = problem
    return {
        "id": f"{company.upper()}_CODE_{index:03d}",
        "companies": [COMPANIES[company]["name"]],
        "category": "coding",
        "section": "programming",
        "topic": topic,
        "subtopic": title,
        "difficulty": ("easy", "medium", "hard", "medium", "easy", "medium", "hard", "medium", "hard", "medium")[index - 1],
        "question_type": "coding",
        "question": statement,
        "input_format": input_format,
        "output_format": output_format,
        "constraints": constraints,
        "sample_test_cases": [{"input": i, "output": o} for i, o in samples],
        "hidden_test_cases": [],
        "supported_languages": ["Python", "Java", "C++"],
        "time_limit": 1200,
        "marks": 10,
        "explanation": explanation,
        "is_active": True,
    }


def build_banks():
    source = json.loads(SOURCE.read_text(encoding="utf-8"))
    # Reject malformed source questions instead of copying an answer that is
    # absent from its options into the company banks.
    active = [
        q for q in source
        if q.get("question") and isinstance(q.get("options"), list)
        and len(q["options"]) == 4 and q.get("answer") in q.get("options", [])
        and q.get("explanation")
    ]
    aptitude_by_difficulty = {
        d: [q for q in active if q.get("topic") != "Technical Aptitude" and q.get("difficulty", "").casefold() == d]
        for d in ("easy", "medium", "hard")
    }
    technical = [q for q in active if q.get("topic") == "Technical Aptitude"]
    if any(len(aptitude_by_difficulty[d]) < need for d, need in (("easy", 6), ("medium", 15), ("hard", 9))):
        raise ValueError("The existing bank does not contain enough aptitude items for one company.")
    if len(technical) < 30:
        raise ValueError("At least 30 technical practice questions are required in question_bank/questions.json.")

    used = {"easy": 0, "medium": 0, "hard": 0}
    OUTPUT.mkdir(parents=True, exist_ok=True)
    for company, config in COMPANIES.items():
        bank = []
        index = 1
        for difficulty, count in (("easy", 6), ("medium", 15), ("hard", 9)):
            pool = aptitude_by_difficulty[difficulty]
            start = used[difficulty]
            batch = [pool[(start + offset) % len(pool)] for offset in range(count)]
            used[difficulty] += count
            sections = config["aptitude_sections"]
            for source_item in batch:
                bank.append(_adapt_mcq(source_item, company, "aptitude", index,
                                       _aptitude_section(source_item["topic"], sections)))
                index += 1

        technical_sections = config["technical_sections"]
        for offset, source_item in enumerate(technical[:30], start=1):
            section = _technical_section(source_item, technical_sections)
            bank.append(_adapt_mcq(source_item, company, "technical", offset, section))

        for offset, problem in enumerate(CODING_PROBLEMS, start=1):
            bank.append(_coding_item(company, offset, problem))

        (OUTPUT / f"{company}.json").write_text(json.dumps(bank, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {"companies": len(COMPANIES), "aptitude_per_company": 30, "technical_per_company": 30, "coding_per_company": len(CODING_PROBLEMS)}


if __name__ == "__main__":
    print(json.dumps(build_banks(), indent=2))
