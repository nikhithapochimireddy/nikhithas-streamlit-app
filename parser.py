import ast
import sys

STDLIB_MODULES = set(sys.stdlib_module_names) if hasattr(sys, "stdlib_module_names") else {
    "os", "sys", "re", "json", "math", "time", "datetime", "pathlib", "typing",
    "collections", "itertools", "functools", "io", "abc", "copy", "enum",
    "dataclasses", "contextlib", "logging", "unittest", "subprocess", "threading",
    "multiprocessing", "socket", "http", "urllib", "hashlib", "base64", "random",
    "string", "struct", "traceback", "inspect", "importlib", "argparse", "csv",
    "sqlite3", "pickle", "shutil", "tempfile", "glob", "fnmatch", "stat",
}

KNOWN_EXTERNAL = {
    "requests", "httpx", "aiohttp", "boto3", "botocore", "sqlalchemy",
    "pymongo", "redis", "celery", "fastapi", "flask", "django", "pydantic",
    "pandas", "numpy", "scipy", "sklearn", "torch", "tensorflow", "openai",
    "anthropic", "stripe", "twilio", "sendgrid", "paramiko", "fabric",
    "psycopg2", "pymysql", "motor", "elasticsearch", "kafka", "pika",
    "pytest", "click", "typer", "rich", "loguru",
}


def detect_dependencies(source_code: str) -> list[str]:
    try:
        tree = ast.parse(source_code)
    except SyntaxError:
        return []

    dependencies = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for n in node.names:
                dependencies.add(n.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom):
            if node.module:
                dependencies.add(node.module.split(".")[0])

    return sorted(dependencies)


def classify_dependencies(deps: list[str]) -> dict:
    stdlib, external, local = [], [], []
    for d in deps:
        if d in STDLIB_MODULES:
            stdlib.append(d)
        elif d in KNOWN_EXTERNAL:
            external.append(d)
        else:
            local.append(d)
    return {"stdlib": stdlib, "external": external, "local": local}


def extract_callables(source_code: str) -> list[dict]:
    """Extract functions and classes with signatures and docstrings."""
    try:
        tree = ast.parse(source_code)
    except SyntaxError:
        return []

    callables = []

    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            args = []
            for arg in node.args.args:
                annotation = ""
                if arg.annotation:
                    try:
                        annotation = f": {ast.unparse(arg.annotation)}"
                    except Exception:
                        pass
                args.append(f"{arg.arg}{annotation}")

            return_annotation = ""
            if node.returns:
                try:
                    return_annotation = f" -> {ast.unparse(node.returns)}"
                except Exception:
                    pass

            docstring = ast.get_docstring(node) or ""
            callables.append({
                "kind": "async_function" if isinstance(node, ast.AsyncFunctionDef) else "function",
                "name": node.name,
                "args": args,
                "returns": return_annotation,
                "docstring": docstring,
                "lineno": node.lineno,
                "is_private": node.name.startswith("_"),
            })

        elif isinstance(node, ast.ClassDef):
            methods = []
            for item in node.body:
                if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    methods.append(item.name)
            docstring = ast.get_docstring(node) or ""
            callables.append({
                "kind": "class",
                "name": node.name,
                "args": [],
                "returns": "",
                "docstring": docstring,
                "lineno": node.lineno,
                "methods": methods,
                "is_private": node.name.startswith("_"),
            })

    return callables


def compute_complexity(source_code: str) -> dict:
    """Estimate cyclomatic complexity and LOC."""
    try:
        tree = ast.parse(source_code)
    except SyntaxError:
        return {"loc": 0, "branch_count": 0, "complexity": "unknown"}

    branch_count = 0
    branch_nodes = (ast.If, ast.For, ast.While, ast.Try, ast.ExceptHandler,
                    ast.With, ast.Assert, ast.comprehension)

    for node in ast.walk(tree):
        if isinstance(node, branch_nodes):
            branch_count += 1

    loc = len([l for l in source_code.splitlines() if l.strip() and not l.strip().startswith("#")])

    if branch_count <= 3:
        complexity = "low"
    elif branch_count <= 8:
        complexity = "medium"
    else:
        complexity = "high"

    return {"loc": loc, "branch_count": branch_count, "complexity": complexity}


def full_analysis(source_code: str) -> dict:
    deps = detect_dependencies(source_code)
    classified = classify_dependencies(deps)
    callables = extract_callables(source_code)
    complexity = compute_complexity(source_code)

    needs_mocking = bool(classified["external"]) or any(
        d in classified["stdlib"] for d in ["subprocess", "os", "socket", "http", "urllib"]
    )

    return {
        "dependencies": deps,
        "classified_deps": classified,
        "callables": callables,
        "complexity": complexity,
        "needs_mocking": needs_mocking,
        "public_functions": [c for c in callables if not c["is_private"] and c["kind"] in ("function", "async_function")],
        "classes": [c for c in callables if c["kind"] == "class"],
    }
