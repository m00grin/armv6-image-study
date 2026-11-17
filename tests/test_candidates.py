"""Tests for parsing Docker Hub's approximate pull counts."""

import unittest

from armv6scan.candidates import bucket_to_int


class PullBuckets(unittest.TestCase):
    def test_forms(self):
        cases = {"995": 995, "1.1K": 1100, "10K+": 10_000, "50K+": 50_000,
                 "1.2M": 1_200_000, "1M+": 1_000_000, "1B+": 1_000_000_000, 4321: 4321}
        for raw, want in cases.items():
            self.assertEqual(bucket_to_int(raw), want, raw)

    def test_unparseable(self):
        for raw in ("", None, "n/a", "1.1X"):
            self.assertIsNone(bucket_to_int(raw))


if __name__ == "__main__":
    unittest.main()
