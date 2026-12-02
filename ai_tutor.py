import os
import logging
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY")

_requested_model = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite").strip()
# The reported model has been retired for new users. Ignore an old .env value
# so every tutor request starts with the replacement model immediately.
MODEL_NAME = (
    "gemini-3.5-flash-lite"
    if _requested_model.lower().split("/")[-1] == "gemini-2.5-flash-lite"
    else _requested_model
)
_configured_fallbacks = [
    model.strip()
    for model in os.getenv("GEMINI_FALLBACK_MODELS", "").split(",")
    if model.strip()
]
# Keep the current lightweight model and a standard Flash model available even
# when .env still names a retired model or contains an outdated fallback list.
_fallbacks = [
    "gemini-3.5-flash-lite",
    "gemini-3.6-flash",
    "gemini-3.1-flash-lite",
    "gemini-3.8-flash",
]
_fallbacks.extend(
    model for model in _configured_fallbacks
    if model.lower().split("/")[-1] != "gemini-2.5-flash-lite"
)
FALLBACK_MODELS = tuple(dict.fromkeys(
    model for model in _fallbacks if model != MODEL_NAME
))
LOGGER = logging.getLogger(__name__)


def _is_dns_resolution_error(error):
    message = str(error).lower()
    return any(
        marker in message
        for marker in (
            "getaddrinfo failed",
            "name or service not known",
            "name resolution failed",
            "temporary failure in name resolution",
            "nodename nor servname provided",
            "errno 11001",
        )
    )

ACTIONS = {
    "1": "Explain this concept in very simple language with an easy example.",
    "2": "Give one useful hint without revealing the answer.",
    "3": "Explain why the correct answer is correct and why the other options are incorrect.",
    "4": "Solve this question using a different method or shortcut.",
    "5": "Generate one similar aptitude question with four options, answer and explanation."
}

RESPONSE_LANGUAGES = {
    "English": "English",
    "Tamil": "Tamil (தமிழ் script)",
    "Hindi": "Hindi (देवनागरी script)",
    "Kannada": "Kannada (ಕನ್ನಡ script)",
}


def ask_ai_tutor(action, question, options=None,
                 correct_answer=None, explanation=None,
                 response_language="English"):

    if not API_KEY:
        return "API key not found. Check your .env file."

    if action not in ACTIONS:
        return "Invalid tutor action."

    language_instruction = RESPONSE_LANGUAGES.get(response_language)
    if language_instruction is None:
        return "Unsupported tutor response language."

    prompt = f"""
You are AptiVerse, a friendly aptitude tutor.

Question: {question}
Options: {options}
Correct answer: {correct_answer}
Existing explanation: {explanation}

Student request: {ACTIONS[action]}

Respond in {language_instruction} only. Use the correct native script for the selected language.
Use simple, clear language suitable for a student.
Explain step by step where needed.
Keep the response short and clear.
For hints, never reveal the correct answer.
For generated questions, write the question, options, answer, and explanation in the selected language.
"""

    retry_options = types.HttpRetryOptions(
        attempts=2,
        initial_delay=0.5,
        max_delay=1.5,
        exp_base=2,
        jitter=0.2,
        http_status_codes=[503, 504],
    )

    client = None
    try:
        client = genai.Client(
            api_key=API_KEY,
            http_options=types.HttpOptions(
                timeout=20000,
                retry_options=retry_options,
            ),
        )

        models_to_try = (MODEL_NAME, *FALLBACK_MODELS)
        last_error = None
        for model_index, model_name in enumerate(models_to_try):
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                )
                return response.text or "No response generated."
            except Exception as error:
                last_error = error
                status_code = getattr(error, "code", None)
                if _is_dns_resolution_error(error):
                    LOGGER.warning("Gemini hostname could not be resolved by this machine.")
                    return (
                        "The AI Tutor cannot connect because a server address could not be "
                        "resolved. Check your internet, DNS, or proxy connection, then try again."
                    )
                error_message = str(error)
                is_unavailable = status_code in (503, 504) or any(
                    str(code) in error_message for code in (503, 504)
                )
                error_text = str(error).lower()
                is_model_unavailable = status_code == 404 and (
                    "model" in error_text
                    and any(term in error_text for term in ("not found", "not available", "no longer"))
                )
                if (is_unavailable or is_model_unavailable) and model_index < len(models_to_try) - 1:
                    if is_unavailable:
                        LOGGER.warning(
                            "Gemini model %s returned a transient 503/504; trying the next configured model.",
                            model_name,
                        )
                    else:
                        LOGGER.warning(
                            "Gemini model %s is unavailable; trying the next configured model.",
                            model_name,
                        )
                    continue
                if is_model_unavailable:
                    LOGGER.error("All configured Gemini tutor models are unavailable.")
                    return (
                        "The AI Tutor model configured for this project is unavailable. "
                        "Check GEMINI_MODEL and GEMINI_FALLBACK_MODELS in your environment."
                    )
                if is_unavailable:
                    LOGGER.warning(
                        "All configured Gemini tutor models returned transient 503/504 errors."
                    )
                    return (
                        "The AI Tutor request timed out or the service is temporarily busy. "
                        "Please try again in a minute. "
                        "Your quiz progress has been saved."
                    )
                LOGGER.exception("Gemini AI Tutor request failed on model %s.", model_name)
                return f"AI Tutor Error: {str(error)}"

        if last_error:
            LOGGER.warning("Gemini AI Tutor exhausted its configured models.")
        return "The AI Tutor is temporarily unavailable. Please try again shortly."
    except Exception as error:
        status_code = getattr(error, "code", None)
        if _is_dns_resolution_error(error):
            LOGGER.warning("Gemini hostname lookup failed while initializing the request.")
            return (
                "The AI Tutor cannot connect because a server address could not be resolved. "
                "Check your internet, DNS, or proxy connection, then try again."
            )
        if status_code in (503, 504) or any(code in str(error) for code in ("503", "504")):
            LOGGER.warning("Gemini AI Tutor client request returned a transient 503/504 error.")
            return "The AI Tutor request timed out or is temporarily busy. Please try again in a minute."
        LOGGER.exception("Could not initialize the Gemini AI Tutor client.")
        return f"AI Tutor Error: {str(error)}"
    finally:
        if client is not None:
            try:
                client.close()
            except Exception:
                LOGGER.debug("Gemini client cleanup failed.", exc_info=True)





def run_ai_tutor(question, options=None,
                 correct_answer=None, explanation=None,
                 response_language="English"):

    print("\n========== APTIVERSE AI TUTOR ==========")

    labels = {
        "1": "Explain Simply",
        "2": "Give Me a Hint",
        "3": "Explain Correct Answer",
        "4": "Show Another Method",
        "5": "Generate Similar Question"
    }

    for key, label in labels.items():
        print(f"{key}. {label}")

    choice = input("\nChoose an option (1-5): ").strip()

    if choice not in ACTIONS:
        print("Invalid choice.")
        return

    print("\nAI Tutor is thinking...\n", flush=True)

    result = ask_ai_tutor(
        choice,
        question,
        options,
        correct_answer,
        explanation,
        response_language,
    )

    print("\n========== AI TUTOR RESPONSE ==========")
    print(result)
    print("=======================================")
