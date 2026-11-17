"""Layers made of several gzip members must be read completely (tier 1 finding)."""

import gzip
import io
import tarfile
import unittest

from armv6scan.scan import MultiGzip, _decompressed_stream, _read_tar


def tar_bytes(names):
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w", format=tarfile.USTAR_FORMAT) as tf:
        for n in names:
            data = (n * 300).encode()
            ti = tarfile.TarInfo(n)
            ti.size = len(data)
            tf.addfile(ti, io.BytesIO(data))
    return buf.getvalue()


def split_gzip(raw, cuts):
    out, last = b"", 0
    for c in list(cuts) + [len(raw)]:
        out += gzip.compress(raw[last:c])
        last = c
    return out


class MultiMember(unittest.TestCase):
    def setUp(self):
        self.raw = tar_bytes([f"f{i}" for i in range(20)])

    def read_names(self, blob):
        stream, mode, cleanup, _ = _decompressed_stream(io.BytesIO(blob), "application/vnd.oci.image.layer.v1.tar+gzip")
        with tarfile.open(fileobj=stream, mode=mode) as tf:
            entries, _, _ = _read_tar(tf)
        cleanup()
        return sorted(entries)

    def test_cut_mid_file(self):
        blob = split_gzip(self.raw, [700, 5000])
        self.assertEqual(len(self.read_names(blob)), 20)

    def test_cut_on_header_boundary_is_not_silently_truncated(self):
        # This is the dangerous case: Python's own "r|gz" stops here without an error.
        cut = [ti.offset for ti in tarfile.open(fileobj=io.BytesIO(self.raw))][5]  # exactly at a header
        blob = split_gzip(self.raw, [cut])
        with tarfile.open(fileobj=io.BytesIO(blob), mode="r|gz") as tf:
            stdlib = sum(1 for _ in tf)
        self.assertEqual(stdlib, 5)  # stdlib stops after the first member, with no error
        self.assertEqual(len(self.read_names(blob)), 20)

    def test_single_member_and_zero_padding(self):
        blob = gzip.compress(self.raw) + b"\\0" * 1024
        self.assertEqual(len(self.read_names(blob)), 20)
        m = MultiGzip(io.BytesIO(split_gzip(self.raw, [1000, 2000])))
        self.assertEqual(m.read(), self.raw)
        self.assertEqual(m.members, 3)


if __name__ == "__main__":
    unittest.main()
