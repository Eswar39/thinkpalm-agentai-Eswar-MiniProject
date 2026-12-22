import json
import os
import re
import time
from google import genai
from google.genai import types
from google.genai.errors import ServerError

MODEL_FALLBACK_CHAIN = [
    "gemini-3.8-flash",
    "gemini-3.5-flash-lite",
    "gemini-3.7-flash",
    "gemini-3.6-flash",
    "gemini-flash-lite-latest",
]


def _parse_json_response(raw_text: str) -> dict:
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    return json.loads(cleaned)


def generate_telco_qa_artifacts(feature_description: str) -> dict:
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY environment variable is not set.")

    client = genai.Client(api_key=api_key)

    prompt = f"""
You are an expert Telco QA Automation Agent. Analyze the following feature description and return a JSON object with exactly three keys:
1. "gherkin": Standard Gherkin/BDD syntax (.feature format) with Scenarios covering happy path and edge cases.
2. "playwright_script": A runnable Python Playwright async test script implementing the Gherkin scenarios.
3. "coverage_report": A Markdown report highlighting coverage gaps, boundary values, timeout/retry paths, and malformed payloads.

Feature Description:
{feature_description}

Return ONLY valid JSON with keys: gherkin, playwright_script, coverage_report.
""".strip()

    config = types.GenerateContentConfig(
        response_mime_type="application/json",
        temperature=0.2,
    )

    last_error = None
    for model_name in MODEL_FALLBACK_CHAIN:
        for attempt in range(2):
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                    config=config,
                )
                return _parse_json_response(response.text)
            except ServerError as exc:
                last_error = exc
                if attempt == 0:
                    time.sleep(1.5)
            except json.JSONDecodeError:
                # If a fallback model returned non-JSON despite mime config, try next model
                break

    raise RuntimeError(
        f"Generation failed after retries across fallback models: {last_error}"
    )
