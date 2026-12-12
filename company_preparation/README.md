# Company-Wise Preparation

This package adds AptiVerse practice tracks for TCS, Infosys, Accenture, Wipro,
and Cognizant. The question banks are practice simulations and do not claim to
match official hiring assessments.

The MCQ banks are static JSON files under `question_banks/`. Run the validator
from the project root with:

```powershell
.\venv\Scripts\python.exe -m company_preparation.validate_question_banks
```

Coding submissions are never executed inside the Streamlit process. The project
`.env` is configured for OnlineCompiler.io's Judge0-compatible endpoint:
`https://api.onlinecompiler.io/api/judge0`. Its free tier currently advertises
100,000 runs per month without a credit card. Create a free API key and place it
in `JUDGE0_API_KEY`; the app will not send submissions until the key is set.

For a protected self-hosted endpoint, replace the URL and key with:

```text
JUDGE0_API_URL=https://your-judge0-host
JUDGE0_API_KEY=your-auth-token

# RapidAPI alternative (metered):
JUDGE0_API_URL=https://judge0-ce.p.rapidapi.com
JUDGE0_API_KEY=your-rapidapi-key
JUDGE0_API_HOST=judge0-ce.p.rapidapi.com
```

If a self-hosted instance uses different language IDs, set
`JUDGE0_LANGUAGE_PYTHON_ID`, `JUDGE0_LANGUAGE_JAVA_ID`, and
`JUDGE0_LANGUAGE_CPP_ID`. The defaults target the language IDs currently
published by Judge0 CE.

For local self-hosting, `http://127.0.0.1:2358` is also accepted. The public
`ce.judge0.com` endpoint blocked the previous test request in this environment,
so it is not configured.
`JUDGE0_API_KEY` and `JUDGE0_API_HOST` depend on the selected provider. Never
commit real credentials. The adapter uses asynchronous submission tokens and
polling rather than Judge0's discouraged `wait=true` mode. It applies a
two-second CPU, five-second wall-time, and 128 MB memory limit. Only public
sample inputs are sent to the runner; hidden test cases are not stored in the
public bank or displayed to students.
