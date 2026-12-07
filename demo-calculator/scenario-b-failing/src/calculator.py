"""Simple calculator module for TestPilot ICT Expo demonstration (Scenario B: Failing)."""


def add(a: float, b: float) -> float:
    return a + b


def subtract(a: float, b: float) -> float:
    # Deliberate harmless logical defect for demonstration: adds instead of subtracts
    return a + b


def multiply(a: float, b: float) -> float:
    return a * b


def divide(a: float, b: float) -> float:
    if b == 0:
        raise ValueError("Cannot divide by zero.")
    return a / b
