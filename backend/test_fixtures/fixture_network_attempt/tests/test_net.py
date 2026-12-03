# Harmless network attempt fixture for Docker --network none verification ONLY
import urllib.request

def test_network_blocked():
    urllib.request.urlopen("https://example.com", timeout=2)
