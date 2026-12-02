"""
ai_client.py — thin wrapper around the Anthropic Messages API.

All Anthropic-specific request and response structures are confined here.
Callers receive a plain normalised dict with keys: text, options,
correct_index, and feedback.  Any failure (timeout, HTTP error, or
malformed JSON in the response) is raised as an exception; the caller
(question_generator.py) decides whether to retry or fall back to the
question bank.
"""

import json

import requests

from config import AI_API_KEY, AI_API_URL, AI_MODEL

# The instruction text is kept as a constant so it can be read and tested
# independently without constructing a full prompt dict.
_INSTRUCTION = (
    "Generate one multiple-choice Python quiz question. "
    "Return JSON with keys: text (string), options (array of exactly 4 strings), "
    "correct_index (0-based integer), "
    "feedback (string explaining why the correct answer is right)."
)

# Maximum number of tokens the model is allowed to generate.
# 512 is enough for a short question, four options, and one sentence of feedback.
_MAX_TOKENS = 512


def generate_question(topic: str) -> dict:
    """Call the Anthropic Messages API and return a normalised question dict.

    Parameters
    ----------
    topic:
        One of the six canonical topic keys: variables, data_types,
        conditions, loops, functions, lists.

    Returns
    -------
    dict
        A normalised question with keys:
          - text          (str)   — the question prompt
          - options       (list)  — exactly 4 answer strings
          - correct_index (int)   — 0-based index of the correct option
          - feedback      (str)   — explanation of the correct answer

    Raises
    ------
    requests.Timeout
        If the HTTP request to AI_API_URL exceeds 10 seconds.
    requests.HTTPError
        If the response carries a non-2xx status code.
    ValueError
        If the content text in the response is not valid JSON or is missing.
    """

    # Build the logical prompt as a JSON string.  Sending it as plain text
    # inside the user message means the model returns a JSON object we can
    # parse directly.
    prompt_text = json.dumps(
        {
            "topic": topic,
            "difficulty": "beginner",
            "instruction": _INSTRUCTION,
        }
    )

    # Anthropic Messages API request body.
    # - model: read from config so it is never hardcoded here.
    # - max_tokens: upper bound on the generated response.
    # - messages: a single user turn containing the prompt text.
    request_body = {
        "model": AI_MODEL,
        "max_tokens": _MAX_TOKENS,
        "messages": [
            {"role": "user", "content": prompt_text},
        ],
    }

    # Anthropic-specific headers.
    # x-api-key identifies the caller; anthropic-version pins the API
    # contract so a future breaking change doesn't silently corrupt responses.
    headers = {
        "x-api-key": AI_API_KEY,
        "anthropic-version": "2023-06-01",
        "content-type": "application/json",
    }

    # requests.Timeout propagates to the caller unchanged — it is the
    # expected signal that this slot needs a bank fallback.
    response = requests.post(AI_API_URL, json=request_body, headers=headers, timeout=10)

    # Raise immediately for 4xx / 5xx responses; the caller handles the
    # resulting requests.HTTPError as a "needs bank fallback" condition.
    response.raise_for_status()

    response_json = response.json()

    # The Anthropic Messages API returns generated text inside:
    #   response_json["content"][0]["text"]
    # Any other structure is unexpected and treated as a failure.
    try:
        raw_text = response_json["content"][0]["text"]
    except (KeyError, IndexError, TypeError) as exc:
        raise ValueError(
            f"Unexpected AI response structure — could not locate content text: "
            f"{response_json!r}"
        ) from exc

    # The model is instructed to return a JSON object.  Parse it and
    # surface a clear error if it arrives as something else.
    try:
        question_data = json.loads(raw_text)
    except json.JSONDecodeError as exc:
        raise ValueError(
            f"AI response content is not valid JSON: {raw_text!r}"
        ) from exc

    # Return only the four normalised fields; all Anthropic envelope fields
    # are discarded here so callers never see provider-specific structures.
    return {
        "text": question_data["text"],
        "options": question_data["options"],
        "correct_index": question_data["correct_index"],
        "feedback": question_data["feedback"],
    }
