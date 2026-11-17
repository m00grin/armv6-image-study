import importlib.util
import os
import unittest

spec = importlib.util.spec_from_file_location(
    "analyze", os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "analysis", "analyze.py"))
analyze = importlib.util.module_from_spec(spec)
spec.loader.exec_module(analyze)


class Wilson(unittest.TestCase):
    def test_known_values(self):
        # Reference values for the Wilson score interval, z = 1.96
        lo, hi = analyze.wilson(5, 10)
        self.assertAlmostEqual(lo, 0.2366, places=4)
        self.assertAlmostEqual(hi, 0.7634, places=4)
        lo, hi = analyze.wilson(0, 20)
        self.assertAlmostEqual(lo, 0.0, places=6)
        self.assertAlmostEqual(hi, 0.1611, places=4)

    def test_counts_file(self):
        self.assertTrue(analyze.counts_file({"elf_type": "dyn", "path": "/usr/lib/x.so"}))
        self.assertFalse(analyze.counts_file({"elf_type": "rel", "path": "/usr/lib/x.o"}))
        self.assertFalse(analyze.counts_file({"elf_type": "exec", "path": "/usr/lib/firmware/a.bin"}))


if __name__ == "__main__":
    unittest.main()
