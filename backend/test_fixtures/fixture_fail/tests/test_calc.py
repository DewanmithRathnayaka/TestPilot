from src.calc import add, subtract

def test_add_passes():
    assert add(2, 3) == 5

def test_subtract_fails():
    assert subtract(10, 4) == 999
