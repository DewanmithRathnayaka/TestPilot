"""Pytest suite for student ID and academic email validation."""
from src.validator import is_valid_student_id, is_valid_university_email


def test_valid_student_id():
    assert is_valid_student_id("BICT-2026-042") is True


def test_invalid_student_id():
    assert is_valid_student_id("CS-99") is False


def test_valid_university_email():
    assert is_valid_university_email("student@university.edu") is True
    assert is_valid_university_email("student@uni.ac.lk") is True


def test_invalid_university_email():
    assert is_valid_university_email("user@gmail.com") is False
