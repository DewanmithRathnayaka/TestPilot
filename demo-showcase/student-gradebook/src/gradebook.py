"""Student Gradebook core logic for TestPilot ICT Expo showcase."""
from typing import Dict, List


def calculate_average(scores: List[float]) -> float:
    """Calculates the arithmetic mean of a non-empty list of scores (0-100)."""
    if not scores:
        raise ValueError("Scores list cannot be empty.")
    for s in scores:
        if s < 0 or s > 100:
            raise ValueError(f"Invalid score {s}: must be between 0 and 100.")
    return round(sum(scores) / len(scores), 2)


def assign_letter_grade(average: float) -> str:
    """Maps a numeric average (0-100) to a university letter grade."""
    if average < 0 or average > 100:
        raise ValueError("Average must be between 0 and 100.")
    if average >= 85:
        return "A"
    if average >= 70:
        return "B"
    if average >= 55:
        return "C"
    if average >= 40:
        return "D"
    return "F"


def class_summary(student_scores: Dict[str, List[float]]) -> Dict[str, float]:
    """Computes each student's average score."""
    return {name: calculate_average(scores) for name, scores in student_scores.items()}
