import re
import subprocess
from pathlib import Path


def extract_coverage_percentage(output_text: str) -> int | None:
    match = re.search(r"TOTAL\s+\d+\s+\d+\s+(\d+)%", output_text)
    return int(match.group(1)) if match else None


def parse_test_results(output_text: str) -> list[dict]:
    results = []
    pattern = re.compile(
        r"^([\w/\\.\-]+::[\w\[\],\- ]+)\s+(PASSED|FAILED|ERROR|SKIPPED|XFAIL|XPASS)",
        re.MULTILINE,
    )
    for match in pattern.finditer(output_text):
        test_id = match.group(1)
        status = match.group(2).lower()
        results.append({"name": test_id, "status": status, "detail": ""})

    if results:
        failure_blocks = re.split(r"_{5,}", output_text)
        for block in failure_blocks:
            for r in results:
                short_name = r["name"].split("::")[-1].split("[")[0]
                if short_name in block and r["status"] in ("failed", "error"):
                    detail_lines = [
                        l.strip() for l in block.splitlines()
                        if l.strip() and not l.startswith("_")
                    ][:4]
                    r["detail"] = " | ".join(detail_lines)

    return results


def extract_summary_line(output_text: str) -> str:
    match = re.search(r"=+\s+([\d\w ,]+)\s+in\s+([\d.]+s)\s+=+", output_text)
    if match:
        return f"{match.group(1).strip()} in {match.group(2)}"
    return ""


def run_pytest_with_coverage(
    test_file_path: str | Path,
    module_name: str | None = None,
    extra_pythonpath: str | Path | None = None,
) -> dict:
    """
    Run pytest with coverage and return a rich structured result dict.
    extra_pythonpath: directory to prepend to PYTHONPATH so the source
                      module can be imported (e.g. the prototypes/ folder).
    """
    import os
    test_file_path = str(test_file_path)

    try:
        cmd = [
            "pytest",
            test_file_path,
            "--maxfail=5",
            "--disable-warnings",
            "-v",
            "--tb=short",
        ]

        if module_name:
            cmd.extend([
                f"--cov={module_name}",
                "--cov-report=term-missing",
            ])

        # Build env with extra path so the prototype module is importable
        env = os.environ.copy()
        paths = []
        if extra_pythonpath:
            paths.append(str(Path(extra_pythonpath).resolve()))
        # Always add cwd so local modules resolve
        paths.append(str(Path.cwd()))
        existing = env.get("PYTHONPATH", "")
        if existing:
            paths.append(existing)
        env["PYTHONPATH"] = os.pathsep.join(paths)

        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=60,
            env=env,
        )

        combined = (result.stdout or "") + "\n" + (result.stderr or "")
        coverage_pct = extract_coverage_percentage(combined)
        test_results = parse_test_results(result.stdout or "")
        summary = extract_summary_line(result.stdout or "")

        passed = sum(1 for t in test_results if t["status"] == "passed")
        failed = sum(1 for t in test_results if t["status"] in ("failed", "error"))

        return {
            "success": result.returncode == 0,
            "stdout": result.stdout,
            "stderr": result.stderr,
            "coverage": coverage_pct,
            "command": " ".join(cmd),
            "test_results": test_results,
            "summary": summary,
            "passed_count": passed,
            "failed_count": failed,
            "total_count": len(test_results),
        }

    except subprocess.TimeoutExpired:
        return {
            "success": False,
            "stdout": "",
            "stderr": "pytest timed out after 60 seconds.",
            "coverage": None,
            "command": "",
            "test_results": [],
            "summary": "Timed out",
            "passed_count": 0,
            "failed_count": 0,
            "total_count": 0,
        }
    except Exception as e:
        return {
            "success": False,
            "stdout": "",
            "stderr": str(e),
            "coverage": None,
            "command": "",
            "test_results": [],
            "summary": "Exception",
            "passed_count": 0,
            "failed_count": 0,
            "total_count": 0,
        }
