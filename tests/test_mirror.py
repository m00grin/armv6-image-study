"""Mirror reads must be byte-identical to the digest, or fall back to the primary registry."""

import hashlib
import io
import json
import unittest

from armv6scan.mirror import DigestMismatch, MirroredRegistry, VerifyingStream


def digest(b):
    return "sha256:" + hashlib.sha256(b).hexdigest()


class FakeReg:
    def __init__(self, objects, host="fake", repo="library/x"):
        self.objects, self.host, self.repo, self.ratelimit = objects, host, repo, None

    def _open(self, path, accept, method="GET"):
        key = path.rsplit("/", 1)[1]
        if key not in self.objects:
            raise OSError("404")
        return io.BytesIO(self.objects[key])

    def get_manifest(self, ref):
        return json.loads(self.objects[ref]), ref

    def get_blob_json(self, d):
        return json.loads(self.objects[d])

    def open_blob(self, d):
        return io.BytesIO(self.objects[d])


def mirrored(primary_objs, mirror_objs):
    m = MirroredRegistry.__new__(MirroredRegistry)
    m.primary, m.mirror = FakeReg(primary_objs), FakeReg(mirror_objs, host="mirror")
    m.sources = {"mirror": 0, "primary": 0}
    return m


class Mirror(unittest.TestCase):
    def test_stream_verifies_after_partial_read(self):
        data = b"x" * 5000
        s = VerifyingStream(io.BytesIO(data), digest(data))
        s.read(10)
        s.verify()

    def test_stream_mismatch_raises(self):
        s = VerifyingStream(io.BytesIO(b"tampered"), digest(b"original"))
        with self.assertRaises(DigestMismatch):
            s.verify()

    def test_manifest_from_mirror_when_identical(self):
        body = b'{"a": 1}'
        m = mirrored({digest(body): body}, {digest(body): body})
        self.assertEqual(m.get_manifest(digest(body))[0], {"a": 1})
        self.assertEqual(m.sources, {"mirror": 1, "primary": 0})

    def test_manifest_falls_back_when_mirror_differs(self):
        body = b'{"a": 1}'
        m = mirrored({digest(body): body}, {digest(body): b'{"a": 2}'})
        self.assertEqual(m.get_manifest(digest(body))[0], {"a": 1})
        self.assertEqual(m.sources, {"mirror": 0, "primary": 1})

    def test_blob_falls_back_when_missing(self):
        blob = b"layer"
        m = mirrored({digest(blob): blob}, {})
        s = m.open_blob(digest(blob))
        self.assertEqual(s.read(), blob)
        s.verify()
        self.assertEqual(m.sources, {"mirror": 0, "primary": 1})


if __name__ == "__main__":
    unittest.main()
