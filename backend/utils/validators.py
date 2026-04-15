"""Upload and input validation helpers."""
import os
from typing import Tuple

ALLOWED_EXTENSIONS = {".csv", ".json", ".parquet", ".gz"}
# When .gz, check base name: file.csv.gz -> .csv
MAX_UPLOAD_BYTES = 500 * 1024 * 1024  # 500 MB cap for student tier safety


def safe_filename(name: str) -> str:
    base = os.path.basename(name.replace("\\", "/"))
    return base.replace("..", "_")


def validate_upload_filename(filename: str) -> Tuple[bool, str]:
    name = safe_filename(filename)
    lower = name.lower()
    if not any(lower.endswith(ext) for ext in (".csv", ".json", ".parquet", ".csv.gz", ".json.gz")):
        return False, "Only .csv, .json, .parquet (optionally .gz) are allowed."
    return True, name


def validate_file_size(size: int) -> Tuple[bool, str]:
    if size <= 0:
        return False, "Empty file."
    if size > MAX_UPLOAD_BYTES:
        return False, f"File exceeds maximum size of {MAX_UPLOAD_BYTES // (1024 * 1024)} MB."
    return True, ""
