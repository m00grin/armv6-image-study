"""Registry.allowance: reads the pull allowance with HEAD and never trips the limit check."""

import unittest

from armv6scan.registry import Registry


class FakeRegistry(Registry):
    def __init__(self, remaining):
        super().__init__("registry-1.docker.io", "library/alpine", min_remaining=5)
        self.calls, self.remaining = [], remaining

    def _open(self, path, accept, method="GET"):
        self.calls.append((method, path))
        self._note_ratelimit({"ratelimit-remaining": f"{self.remaining};w=3600"})
        return None


class Allowance(unittest.TestCase):
    def test_low_allowance_is_reported_not_raised(self):
        r = FakeRegistry(2)
        self.assertEqual(r.allowance("sha256:abc"), 2)
        self.assertEqual(r.calls, [("HEAD", "/manifests/sha256:abc")])
        self.assertEqual(r.min_remaining, 5)

    def test_full_allowance(self):
        self.assertEqual(FakeRegistry(200).allowance(), 200)


if __name__ == "__main__":
    unittest.main()
