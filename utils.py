import os
from pathlib import Path


def save_uploaded_file(uploaded_file, upload_dir: str | Path = "prototypes") -> tuple[str, str]:
    upload_dir = Path(upload_dir)
    upload_dir.mkdir(parents=True, exist_ok=True)

    file_path = upload_dir / uploaded_file.name
    file_path.write_bytes(uploaded_file.getbuffer())

    source_code = uploaded_file.getvalue().decode("utf-8")
    return uploaded_file.name, source_code


def save_generated_test(module_name: str, test_code: str, output_dir: str | Path = "generated_tests") -> Path:
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    file_path = output_dir / f"test_{module_name}.py"
    file_path.write_text(test_code, encoding="utf-8")
    return file_path


def read_prototype_files(prototype_dir: str | Path = "prototypes") -> list[str]:
    return [f.name for f in Path(prototype_dir).glob("*.py")]
