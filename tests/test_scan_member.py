"""_scan_member must not crash on a file that only starts like an ELF file."""

import io
import tarfile
import unittest

from armv6scan.scan import _scan_member


def member(data, name="x"):
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w") as tf:
        ti = tarfile.TarInfo(name)
        ti.size = len(data)
        tf.addfile(ti, io.BytesIO(data))
    buf.seek(0)
    tf = tarfile.open(fileobj=buf, mode="r")
    return tf, tf.getmembers()[0]


class ShortElf(unittest.TestCase):
    def test_magic_only_file_is_not_elf(self):
        tf, ti = member(b"\x7fELF" + b"\x01" * 10)
        rec = _scan_member(tf, ti, "x")
        self.assertFalse(rec.get("elf"))
        self.assertIn("note", rec)


if __name__ == "__main__":
    unittest.main()
