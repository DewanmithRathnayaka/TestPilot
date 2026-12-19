"""Student ID and email format validation helpers."""
import re


def is_valid_student_id(student_id: str) -> bool:
    """Checks university ID format like 'BICT-2026-001'."""
    return bool(re.fullmatch(r"BICT-\d{4}-\d{3}", student_id.strip()))


def is_valid_university_email(email: str) -> bool:
    """Checks whether an email belongs to an academic .edu or .ac domain."""
    return bool(re.fullmatch(r"[\w.\-]+@[\w.\-]+\.(edu|ac\.[a-z]{2})", email.strip().lower()))
