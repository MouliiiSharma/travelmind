import os
import time
from dotenv import load_dotenv
from google import genai

load_dotenv()


PRIMARY_MODEL = "gemini-2.5-flash"
FALLBACK_MODEL = "gemini-2.5-flash-lite"


def get_genai_client():
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        # Streamlit Community Cloud: key lives in the app's Secrets settings.
        try:
            import streamlit as st
            api_key = st.secrets.get("GEMINI_API_KEY")
        except Exception:
            api_key = None
    if not api_key:
        raise ValueError("GEMINI_API_KEY not found (set it in .env locally, or in Streamlit Secrets when deployed)")
    return genai.Client(api_key=api_key)


def is_retryable_error(error_text):
    error_text = error_text.lower()
    retry_keywords = [
        "503",
        "unavailable",
        "high demand",
        "overloaded",
        "resource_exhausted",
        "429",
        "quota",
        "rate limit",
        "timeout",
        "connection",
        "500",
        "502",
        "504"
    ]
    return any(word in error_text for word in retry_keywords)


def try_generate(client, prompt, model_name):
    response = client.models.generate_content(
        model=model_name,
        contents=prompt
    )

    if response and getattr(response, "text", None):
        return response.text

    return None


def generate_with_fallback(prompt, fallback_text, model_name=PRIMARY_MODEL, retries=3):
    client = get_genai_client()

    for attempt in range(retries + 1):
        try:
            text = try_generate(client, prompt, model_name)
            if text:
                return text, model_name

        except Exception as e:
            error_text = str(e)

            if is_retryable_error(error_text):
                if attempt < retries:
                    wait_time = min(2 ** attempt, 8)
                    time.sleep(wait_time)
                    continue
            else:
                print(f"[genai_helper] non-retryable API error: {e}")
                return fallback_text, "error"

    for attempt in range(2):
        try:
            text = try_generate(client, prompt, FALLBACK_MODEL)
            if text:
                return text, FALLBACK_MODEL

        except Exception as e:
            error_text = str(e)

            if is_retryable_error(error_text):
                if attempt < 1:
                    time.sleep(2)
                    continue
            else:
                print(f"[genai_helper] non-retryable API error: {e}")
                return fallback_text, "error"

    return fallback_text, "fallback"