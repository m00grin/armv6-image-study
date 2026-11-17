"""Read Docker Hub images through a mirror, verifying every byte (scanner 0.3.0).

A pull-through mirror such as mirror.gcr.io serves the same content-addressed
objects as Docker Hub. Because every manifest and layer is fetched by its SHA-256
digest, the scanner can prove it got the same bytes: manifests are hashed before
use, and layer streams are hashed as they are read and drained to the end, then
checked before their result is cached. Anything the mirror does not have, or
anything that fails the check, comes from Docker Hub instead. Tag lookups (HEAD,
free on Docker Hub) always go to Docker Hub.
"""

import hashlib
import json

from .registry import Registry


class DigestMismatch(Exception):
    pass


class VerifyingStream:
    """File-like wrapper that hashes everything read; verify() drains and checks."""

    def __init__(self, resp, digest):
        self.resp, self.digest = resp, digest
        self.h = hashlib.sha256()

    def read(self, n=-1):
        data = self.resp.read() if n is None or n < 0 else self.resp.read(n)
        self.h.update(data)
        return data

    def verify(self):
        while True:
            chunk = self.resp.read(1 << 20)
            if not chunk:
                break
            self.h.update(chunk)
        got = "sha256:" + self.h.hexdigest()
        if got != self.digest:
            raise DigestMismatch(f"blob {self.digest} arrived as {got}")


class MirroredRegistry:
    def __init__(self, primary, mirror_host):
        self.primary = primary
        self.mirror = Registry(mirror_host, primary.repo, min_remaining=0)
        self.sources = {"mirror": 0, "primary": 0}

    def __getattr__(self, name):  # ratelimit, manifest_gets, authenticated, ...
        return getattr(self.primary, name)

    def head_manifest(self, ref):
        return self.primary.head_manifest(ref)

    def tags(self, *a, **k):
        return self.primary.tags(*a, **k)

    def get_manifest(self, ref):
        if ref.startswith("sha256:"):
            try:
                from .registry import ACCEPT_MANIFEST
                body = self.mirror._open("/manifests/" + ref, ACCEPT_MANIFEST).read()
                if "sha256:" + hashlib.sha256(body).hexdigest() == ref:
                    self.sources["mirror"] += 1
                    return json.loads(body), ref
            except Exception:  # noqa: BLE001  (missing on the mirror: fall back)
                pass
        self.sources["primary"] += 1
        return self.primary.get_manifest(ref)

    def get_blob_json(self, digest):
        try:
            body = self.mirror._open("/blobs/" + digest, "*/*").read()
            if "sha256:" + hashlib.sha256(body).hexdigest() == digest:
                self.sources["mirror"] += 1
                return json.loads(body)
        except Exception:  # noqa: BLE001
            pass
        self.sources["primary"] += 1
        return self.primary.get_blob_json(digest)

    def open_blob(self, digest):
        try:
            resp = self.mirror._open("/blobs/" + digest, "*/*")
            self.sources["mirror"] += 1
        except Exception:  # noqa: BLE001
            resp = self.primary.open_blob(digest)
            self.sources["primary"] += 1
        return VerifyingStream(resp, digest)
