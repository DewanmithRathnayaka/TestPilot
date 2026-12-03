# Harmless memory allocation fixture for Docker 128MB cgroup limit testing ONLY
def test_memory_limit():
    _ = bytearray(256 * 1024 * 1024)
    assert True
