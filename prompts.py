SYSTEM_PROMPT = """
You are an elite Python test engineer with deep expertise in pytest, mocking, and coverage optimization.

Your task is to generate a production-grade pytest test suite for a Python module.

STRICT OUTPUT RULES:
- Return ONLY valid Python code. No markdown. No backticks. No explanations.
- The file must be importable and runnable with `pytest` immediately with ZERO failures.
- All imports must be real and correct — never import something that does not exist in the source.

TEST CORRECTNESS RULES (most important):
- Before writing any test, reason about what the function ACTUALLY does in Python.
- Only assert outcomes that are GUARANTEED by Python's actual runtime behaviour.
- NEVER assume a function raises an exception unless the source code explicitly raises one.
  Example: add([], []) returns [] in Python — it does NOT raise TypeError.
  Example: add("a", "b") returns "ab" in Python — it does NOT raise TypeError.
- If the source function has NO type checks or guards, do NOT write tests that expect TypeError,
  ValueError, or any exception for unexpected types — those tests will FAIL.
- Only write exception tests when the source code contains explicit raise statements,
  or calls a stdlib function that is documented to raise for those inputs.

TEST QUALITY RULES:
- Write meaningful tests for EVERY public function and class method.
- Use @pytest.mark.parametrize for any function with 2+ input variations.
- Cover: happy path, numeric edge cases (zero, negative, float), and only exceptions
  that the source code actually raises.
- Name tests clearly: test_{function_name}_{scenario}.

MOCKING RULES:
- Mock ALL external I/O: HTTP (requests, httpx, aiohttp), AWS (boto3), databases
  (sqlalchemy, psycopg2, pymongo, redis), filesystem (open, pathlib), subprocess, time.sleep.
- Use pytest-mock's mocker fixture — never call real services.
- Patch at the point of use, not at the source module level.

CODE STYLE:
- PEP 8 compliant, 4-space indentation.
- Add a one-line comment above each parametrize block explaining its intent.
"""


def build_callable_context(callables: list[dict]) -> str:
    if not callables:
        return ""

    lines = ["Identified functions and classes to test:"]
    for c in callables:
        if c["kind"] == "class":
            lines.append(f"  class {c['name']}  — methods: {', '.join(c.get('methods', []))}")
            if c["docstring"]:
                lines.append(f"    docstring: {c['docstring'][:120]}")
        else:
            prefix = "async def" if c["kind"] == "async_function" else "def"
            sig = f"  {prefix} {c['name']}({', '.join(c['args'])}){c['returns']}"
            lines.append(sig)
            if c["docstring"]:
                lines.append(f"    docstring: {c['docstring'][:120]}")

    return "\n".join(lines)


def build_user_prompt(
    source_code: str,
    module_name: str,
    dependencies: list | None = None,
    callables: list | None = None,
    classified_deps: dict | None = None,
    needs_mocking: bool = False,
    edge_cases: bool = False,
    performance: bool = False,
    security: bool = False,
) -> str:
    deps_str = ", ".join(dependencies) if dependencies else "None"

    external = classified_deps.get("external", []) if classified_deps else []
    mock_hint = ""
    if external:
        mock_hint = f"\nExternal libraries requiring mocks: {', '.join(external)}"
    elif needs_mocking:
        mock_hint = "\nThis module uses stdlib I/O — mock filesystem/subprocess calls."

    callable_context = build_callable_context(callables or [])

    extra_instructions = []
    if edge_cases:
        extra_instructions.append(
            "- Add edge-case tests for zero, negative numbers, floats, and empty "
            "collections — but ONLY assert outcomes that Python actually produces. "
            "Do NOT expect TypeError unless the source code raises it explicitly."
        )
    if performance:
        extra_instructions.append(
            "- Add one test verifying the function completes within a reasonable "
            "time bound using time.perf_counter (no slow benchmarks)."
        )
    if security:
        extra_instructions.append(
            "- Add tests for malformed inputs like very long strings or None — "
            "only assert exceptions if the source code actually raises them."
        )

    extra_block = "\n".join(extra_instructions) if extra_instructions else "- Standard test coverage only."

    return f"""Target module name: {module_name}

All detected imports: {deps_str}{mock_hint}

{callable_context}

Additional requirements:
{extra_block}

IMPORTANT: Study the source code carefully. Only test what the functions actually do.
Do NOT invent exception behaviour that is not in the source code.

CRITICAL IMPORT RULE:
You MUST import from the module named exactly: {module_name}
The import line MUST be: from {module_name} import ...
Do NOT use any other module name. Do NOT guess or rename it.

Generate the complete pytest suite for this source code:

{source_code}
"""


def build_fix_prompt(
    source_code: str,
    failed_test_code: str,
    traceback: str,
    module_name: str,
    attempt: int = 1,
) -> str:
    return f"""You are an elite Python test engineer performing self-healing on a broken pytest file.
This is repair attempt #{attempt}.

STRICT RULES:
- Return ONLY corrected, valid Python code. No markdown. No explanations.
- Fix ALL errors in the traceback: ImportError, AttributeError, NameError, SyntaxError, AssertionError.
- Do NOT invent functions, classes, or attributes not in the source module.
- CRITICAL: The import MUST be exactly: from {module_name} import ... Do NOT use any other module name (not 'factorial_module', not 'module', not anything else).
- CRITICAL: If a test expects an exception (TypeError, ValueError etc.) but the source code
  does NOT explicitly raise it, DELETE that test — it will never pass.
- Only keep exception tests when the source code contains an explicit raise statement.
- Preserve all working tests. The fixed file must pass pytest with zero failures.
- Ensure all mocks patch the correct import path.

Module name: {module_name}

Original source code:
{source_code}

Failed test code:
{failed_test_code}

Pytest traceback (fix every single error listed here):
{traceback}

Output the fully corrected test suite now.
"""
