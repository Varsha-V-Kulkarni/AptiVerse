"""Coding-problem browser with opt-in Judge0 execution; never runs code locally."""
import json
import os
import time
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
from urllib.request import Request, urlopen

import streamlit as st

from .company_config import get_company_config
from .company_database import save_coding_attempt
from .company_engine import filter_questions


LANGUAGE_ID_DEFAULTS = {
    "Python": ("JUDGE0_LANGUAGE_PYTHON_ID", 109),  # Python 3.13.2
    "Java": ("JUDGE0_LANGUAGE_JAVA_ID", 91),      # Java 17
    "C++": ("JUDGE0_LANGUAGE_CPP_ID", 105),       # C++ GCC 14.1
}


def _language_id(language):
    env_name, default_id = LANGUAGE_ID_DEFAULTS[language]
    return int(os.getenv(env_name, str(default_id)))


def _judge0_headers(api_key):
    headers = {"Content-Type": "application/json", "Accept": "application/json"}
    if api_key:
        rapidapi_host = os.getenv("JUDGE0_API_HOST", "").strip()
        if rapidapi_host:
            headers["X-RapidAPI-Key"] = api_key
            headers["X-RapidAPI-Host"] = rapidapi_host
        else:
            headers["X-Auth-Token"] = api_key
    return headers


def _request_json(url, headers, payload=None, timeout=10):
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    request = Request(url, data=data, headers=headers, method="POST" if data is not None else "GET")
    with urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def _judge0_submission(endpoint, api_key, language, source, stdin):
    """Create then poll one bounded Judge0 submission; avoid wait=true."""
    parsed = urlsplit(endpoint.strip())
    local_http = parsed.scheme == "http" and parsed.hostname in {"localhost", "127.0.0.1", "::1"}
    if parsed.scheme != "https" and not local_http:
        raise ValueError("Judge0 endpoint must use HTTPS (HTTP is allowed only for loopback self-hosting)")
    query = dict(parse_qsl(parsed.query, keep_blank_values=True))
    query.setdefault("base64_encoded", "false")
    query.pop("wait", None)
    submissions_path = parsed.path.rstrip("/")
    if not submissions_path.endswith("/submissions"):
        submissions_path += "/submissions"
    submissions_url = urlunsplit((parsed.scheme, parsed.netloc, submissions_path, "", ""))
    create_url = urlunsplit((parsed.scheme, parsed.netloc, submissions_path, urlencode(query), ""))
    headers = _judge0_headers(api_key)
    created = _request_json(create_url, headers, {
        "source_code": source,
        "language_id": _language_id(language),
        "stdin": stdin,
        "cpu_time_limit": 2,
        "cpu_extra_time": 0.5,
        "wall_time_limit": 5,
        "memory_limit": 128000,
        "max_file_size": 1024,
    })
    # Some compatible providers allow synchronous results despite the default
    # asynchronous flow; accept one if returned, otherwise poll the token.
    if isinstance(created.get("status"), dict) and created["status"].get("id", 0) >= 3:
        return created
    token = created.get("token")
    if not token:
        raise ValueError(created.get("error") or "Judge0 did not return a submission token")
    token_url = submissions_url + "/" + token
    poll_query = {"base64_encoded": "false", "fields": "stdout,stderr,compile_output,status,token"}
    poll_url = token_url + "?" + urlencode(poll_query)
    deadline = time.monotonic() + 25
    pause = 0.8
    while time.monotonic() < deadline:
        time.sleep(pause)
        result = _request_json(poll_url, headers, timeout=10)
        status = result.get("status") or {}
        if status.get("id", 0) >= 3:
            return result
        pause = min(1.5, pause + 0.2)
    return {"status": {"id": 0, "description": "Timed out waiting for Judge0"},
            "stdout": None, "stderr": "The Judge0 submission remained queued or processing."}


def evaluate_public_samples(question, language, source):
    """Evaluate public samples only through an explicitly configured HTTPS runner."""
    endpoint = os.getenv("JUDGE0_API_URL", "").strip()
    api_key = os.getenv("JUDGE0_API_KEY", "").strip()
    if not endpoint:
        return {"configured": False, "passed": 0, "total": 0,
                "status": "Practice only - not executed", "cases": []}
    host = urlsplit(endpoint).hostname or ""
    if host.endswith(".rapidapi.com") and (not api_key or not os.getenv("JUDGE0_API_HOST", "").strip()):
        return {"configured": False, "passed": 0, "total": 0,
                "status": "Add JUDGE0_API_KEY and JUDGE0_API_HOST to .env to enable RapidAPI.", "cases": []}
    if host == "api.onlinecompiler.io" and not api_key:
        return {"configured": False, "passed": 0, "total": 0,
                "status": "Create a free OnlineCompiler API key and add it as JUDGE0_API_KEY in .env.", "cases": []}
    if language not in LANGUAGE_ID_DEFAULTS:
        return {"configured": True, "passed": 0, "total": 0, "status": "Unsupported language mapping", "cases": []}
    parsed_endpoint = urlsplit(endpoint)
    local_http = parsed_endpoint.scheme == "http" and parsed_endpoint.hostname in {"localhost", "127.0.0.1", "::1"}
    if parsed_endpoint.scheme != "https" and not local_http:
        return {"configured": True, "passed": 0, "total": 0,
                "status": "Runner URL must use HTTPS (except loopback self-hosting)", "cases": []}
    cases = []
    try:
        for sample in question.get("sample_test_cases", []):
            result = _judge0_submission(endpoint, api_key, language, source, sample["input"])
            status = (result.get("status") or {}).get("description", "Unknown")
            actual = (result.get("stdout") or "").strip()
            expected = str(sample["output"]).strip()
            passed = status.casefold() == "accepted" and actual == expected
            cases.append({"passed": passed, "status": status, "expected": expected,
                          "actual": actual, "stderr": (result.get("stderr") or result.get("compile_output") or "").strip()})
    except (HTTPError, URLError, TimeoutError, OSError, ValueError, KeyError) as exc:
        return {"configured": True, "passed": sum(c["passed"] for c in cases),
                "total": len(question.get("sample_test_cases", [])),
                "status": f"Runner error: {exc}", "cases": cases}
    passed = sum(case["passed"] for case in cases)
    return {"configured": True, "passed": passed, "total": len(cases),
            "status": "Accepted" if passed == len(cases) else "Some public samples failed", "cases": cases}


def display_coding_practice(user_id, company):
    config = get_company_config(company)
    st.subheader(f"{config['name']} · Coding Practice")
    st.caption("AptiVerse practice problems. These are not represented as official company questions.")
    problems = filter_questions(config["slug"], category="coding")
    topics = sorted({p["topic"] for p in problems})
    left, right = st.columns(2)
    with left:
        topic = st.selectbox("Problem topic", topics, key=f"{config['slug']}_code_topic")
    with right:
        difficulty = st.selectbox("Difficulty", ["All", "easy", "medium", "hard"], key=f"{config['slug']}_code_difficulty")
    choices = [p for p in problems if p["topic"] == topic and (difficulty == "All" or p["difficulty"] == difficulty)]
    if not choices:
        st.info("No coding problems match these filters yet.")
        return
    problem = st.selectbox("Choose a problem", choices, format_func=lambda p: f"{p['subtopic']} · {p['difficulty'].title()}", key=f"{config['slug']}_code_problem")
    st.markdown(f"### {problem['subtopic']}")
    st.write(problem["question"])
    st.markdown(f"**Input:** {problem['input_format']}  \n**Output:** {problem['output_format']}  \n**Constraints:** {', '.join(problem['constraints'])}")
    for i, sample in enumerate(problem["sample_test_cases"], 1):
        with st.expander(f"Sample {i}"):
            st.code(f"Input\n{sample['input']}\nOutput\n{sample['output']}")
    language = st.selectbox("Language", problem["supported_languages"], key=f"{config['slug']}_code_language")
    code_key = f"{config['slug']}_{problem['id']}_source"
    code = st.text_area("Your code", key=code_key, height=260, placeholder="Write or paste your solution here...")
    if os.getenv("JUDGE0_API_URL", "").strip() and os.getenv("JUDGE0_API_KEY", "").strip():
        st.caption("Configured Judge0 runner checks public samples over HTTPS. Hidden cases are never sent to the browser.")
    elif (urlsplit(os.getenv("JUDGE0_API_URL", "").strip()).hostname or "").endswith(".rapidapi.com"):
        st.warning("Judge0 endpoint is selected. Add your RapidAPI key and host to `.env` before code execution can be enabled.")
    elif (urlsplit(os.getenv("JUDGE0_API_URL", "").strip()).hostname or "") == "api.onlinecompiler.io" and not os.getenv("JUDGE0_API_KEY", "").strip():
        st.warning("Free Judge0-compatible endpoint selected. Add your OnlineCompiler API key to `.env` to enable public sample checks.")
    else:
        st.warning("Practice-only mode: code is saved for your review but is not executed. Configure Judge0 in environment variables to enable public sample checks.")
    if st.button("Save solution for review", key=f"{config['slug']}_{problem['id']}_submit", type="primary"):
        if not code.strip():
            st.error("Add your solution before saving it.")
        else:
            outcome = evaluate_public_samples(problem, language, code)
            status = outcome["status"]
            save_coding_attempt(user_id, config["name"], problem["id"], language, code,
                                outcome["passed"], outcome["total"], status)
            st.session_state[f"{code_key}_result"] = outcome
    outcome = st.session_state.get(f"{code_key}_result")
    if outcome:
        if not outcome["configured"]:
            st.info(f"Solution saved. {outcome['status']}")
        elif outcome["status"] == "Accepted":
            st.success(f"Public sample checks passed: {outcome['passed']}/{outcome['total']}.")
        else:
            st.warning(f"{outcome['status']} · {outcome['passed']}/{outcome['total']} public samples passed.")
        for number, case in enumerate(outcome["cases"], 1):
            with st.expander(f"Public sample {number}: {'Passed' if case['passed'] else 'Review'}"):
                st.caption(f"Runner status: {case['status']}")
                st.code(f"Expected\n{case['expected']}\nActual\n{case['actual']}")
                if case["stderr"]:
                    st.code(case["stderr"], language="text")
    with st.expander("Approach hint"):
        st.write(problem["explanation"])
