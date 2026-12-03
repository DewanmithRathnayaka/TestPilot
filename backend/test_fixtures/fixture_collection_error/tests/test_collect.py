raise RuntimeError("Simulated collection-time failure")

def test_never_runs():
    assert True
