import pytest

def test_ready():
    assert True

@pytest.mark.skip(reason="Controlled skip fixture")
def test_skipped():
    assert False
