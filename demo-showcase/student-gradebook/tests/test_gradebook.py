"""Pytest suite for gradebook calculations."""
import pytest
from src.gradebook import calculate_average, assign_letter_grade, class_summary


def test_calculate_average_valid():
    assert calculate_average([80, 90, 85]) == 85.0


def test_calculate_average_empty_raises():
    with pytest.raises(ValueError):
        calculate_average([])


def test_calculate_average_out_of_range_raises():
    with pytest.raises(ValueError):
        calculate_average([95, 120])


@pytest.mark.parametrize(
    "avg,expected",
    [(90, "A"), (75, "B"), (60, "C"), (45, "D"), (30, "F")],
)
def test_assign_letter_grade(avg, expected):
    assert assign_letter_grade(avg) == expected


def test_class_summary():
    result = class_summary({"Alice": [80, 90], "Bob": [60, 70]})
    assert result == {"Alice": 85.0, "Bob": 65.0}


@pytest.mark.skip(reason="Weighted GPA transcript export planned for v2")
def test_weighted_gpa_export():
    assert False
