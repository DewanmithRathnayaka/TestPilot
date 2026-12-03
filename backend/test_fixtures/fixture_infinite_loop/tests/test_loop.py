# Harmless infinite loop fixture for Docker watchdog timeout testing ONLY
def test_infinite_loop():
    while True:
        pass
