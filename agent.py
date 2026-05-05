import os
import time
from collections.abc import Generator

from openai import OpenAI, RateLimitError, APIStatusError

from prompts import build_fix_prompt

MODEL = "gpt-4o"
MAX_TOKENS = 4096

MAX_RETRIES = 4
RETRY_DELAYS = [3, 6, 12, 20]


def _get_client(api_key: str | None = None) -> OpenAI:
    key = api_key or os.getenv("OPENAI_API_KEY")
    if not key:
        raise RuntimeError(
            "No API key provided. Enter your OpenAI API key in the sidebar."
        )
    return OpenAI(api_key=key)


def _is_retryable(exc: Exception) -> bool:
    if isinstance(exc, (RateLimitError, APIStatusError)):
        code = getattr(exc, "status_code", None)
        return code in (429, 529)
    msg = str(exc).lower()
    return "rate limit" in msg or "overloaded" in msg or "429" in msg


def _strip_fences(text: str) -> str:
    text = text.strip()
    if text.startswith("```python"):
        text = text[len("```python"):].strip()
    elif text.startswith("```"):
        text = text[3:].strip()
    if text.endswith("```"):
        text = text[:-3].strip()
    return text


def stream_from_openai(prompt: str, api_key: str | None = None) -> Generator[str, None, None]:
    client = _get_client(api_key)
    for attempt in range(MAX_RETRIES):
        try:
            stream = client.chat.completions.create(
                model=MODEL,
                max_tokens=MAX_TOKENS,
                temperature=0,
                stream=True,
                messages=[{"role": "user", "content": prompt}],
            )
            for chunk in stream:
                delta = chunk.choices[0].delta.content
                if delta:
                    yield delta
            return
        except Exception as exc:
            if _is_retryable(exc) and attempt < MAX_RETRIES - 1:
                wait = RETRY_DELAYS[attempt]
                yield f"\n\n⚠️  API rate limited — retrying in {wait}s (attempt {attempt + 1}/{MAX_RETRIES})…\n\n"
                time.sleep(wait)
            else:
                raise RuntimeError(
                    f"API unavailable after {attempt + 1} attempt(s). "
                    "The OpenAI API is rate limited — please wait and try again."
                ) from exc


def generate_with_openai(prompt: str, api_key: str | None = None) -> str:
    client = _get_client(api_key)
    last_exc = None
    for attempt in range(MAX_RETRIES):
        try:
            response = client.chat.completions.create(
                model=MODEL,
                max_tokens=MAX_TOKENS,
                temperature=0,
                messages=[{"role": "user", "content": prompt}],
            )
            text = response.choices[0].message.content or ""
            if not text:
                raise RuntimeError("OpenAI returned no text output.")
            return _strip_fences(text)
        except Exception as exc:
            last_exc = exc
            if _is_retryable(exc) and attempt < MAX_RETRIES - 1:
                time.sleep(RETRY_DELAYS[attempt])
            else:
                break
    raise RuntimeError(
        f"API unavailable after {MAX_RETRIES} attempt(s). "
        "The OpenAI API is rate limited — please wait and try again."
    ) from last_exc


def stream_test_generation(prompt: str, callback, api_key: str | None = None) -> str:
    accumulated = []
    for chunk in stream_from_openai(prompt, api_key=api_key):
        accumulated.append(chunk)
        callback(chunk)
    return _strip_fences("".join(accumulated))


def generate_test_with_ai(
    prompt: str,
    source_code: str,
    module_name: str,
    use_mock: bool = False,
    stream_callback=None,
    api_key: str | None = None,
) -> str:
    if use_mock:
        return _mock_test_response(module_name)
    if stream_callback:
        return stream_test_generation(prompt, stream_callback, api_key=api_key)
    return generate_with_openai(prompt, api_key=api_key)


def heal_test_with_ai(
    source_code: str,
    failed_test_code: str,
    traceback: str,
    module_name: str,
    attempt: int = 1,
    use_mock: bool = False,
    api_key: str | None = None,
) -> str:
    if use_mock:
        return _mock_fixed_test_response(module_name)
    fix_prompt = build_fix_prompt(
        source_code=source_code,
        failed_test_code=failed_test_code,
        traceback=traceback,
        module_name=module_name,
        attempt=attempt,
    )
    return generate_with_openai(fix_prompt, api_key=api_key)


def _mock_test_response(module_name: str) -> str:
    if module_name == "calculator":
        return f"""import pytest
from {module_name} import add, subtract

@pytest.mark.parametrize("a, b, expected", [
    (2, 3, 5),
    (-1, -2, -3),
    (5, 0, 5),
    (0, 0, 0),
])
def test_add_returns_correct_sum(a, b, expected):
    assert add(a, b) == expected


@pytest.mark.parametrize("a, b, expected", [
    (5, 3, 2),
    (3, 5, -2),
    (5, 0, 5),
    (0, 0, 0),
])
def test_subtract_returns_correct_difference(a, b, expected):
    assert subtract(a, b) == expected
"""
    return """import pytest

def test_sample_passes():
    assert 1 + 1 == 2
"""


def _mock_fixed_test_response(module_name: str) -> str:
    return f"""import pytest
from {module_name} import add, subtract

def test_add_basic():
    assert add(1, 2) == 3

def test_subtract_basic():
    assert subtract(5, 2) == 3
"""
