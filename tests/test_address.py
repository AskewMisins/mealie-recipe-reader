"""The key may only travel in plain text at home or in a VPN."""
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from recipe_reader import mealie  # noqa: E402


class Address(unittest.TestCase):
    def test_fine(self):
        for address in (
            "http://192.168.1.20:9925",
            "http://10.0.0.5:9925",
            "http://172.16.3.4",
            "http://127.0.0.1:9925",
            "http://localhost:9925",
            "http://100.100.20.30:9925",  # Tailscale
            "http://[fd7a:115c:a1e0::1]:9925",  # Tailscale, the new kind of address
            "http://[fe80::1]:9925",
            "https://1.1.1.1",
            "https://recipes.example.com",
        ):
            self.assertFalse(mealie.key_would_be_readable(address), address)

    def test_not_fine(self):
        for address in ("http://1.1.1.1:9925", "http://[2606:4700:4700::1111]:9925", "http://[::ffff:1.1.1.1]:9925"):
            self.assertTrue(mealie.key_would_be_readable(address), address)

    def test_a_name(self):
        for ip, bad in (("192.168.1.20", False), ("100.64.0.9", False), ("8.8.8.8", True)):
            with mock.patch("socket.getaddrinfo", return_value=[(2, 1, 6, "", (ip, 0))]):
                self.assertEqual(mealie.key_would_be_readable("http://mealie.example:9925"), bad, ip)


if __name__ == "__main__":
    unittest.main()
