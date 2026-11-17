"""Minimal read-only OCI registry client (anonymous bearer tokens).

Works with Docker Hub, GHCR, Quay, and other registries that follow the
OCI Distribution Spec token flow. Only GET and HEAD requests are sent.
"""

import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

from . import creds as _creds

USER_AGENT = "armv6-image-study/0.1 (+research scanner; read-only)"
ACCEPT_MANIFEST = ",".join([
    "application/vnd.oci.image.index.v1+json",
    "application/vnd.oci.image.manifest.v1+json",
    "application/vnd.docker.distribution.manifest.list.v2+json",
    "application/vnd.docker.distribution.manifest.v2+json",
])


class RateLimited(Exception):
    pass


class _NoAuthOnRedirect(urllib.request.HTTPRedirectHandler):
    """Drop the registry token when a blob redirects to a CDN on another host."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        new = super().redirect_request(req, fp, code, msg, headers, newurl)
        if new is not None and urllib.parse.urlsplit(newurl).netloc != urllib.parse.urlsplit(req.full_url).netloc:
            new.remove_header("Authorization")
        return new


_opener = urllib.request.build_opener(_NoAuthOnRedirect)


def parse_ref(ref):
    """'python:3.12' -> ('registry-1.docker.io', 'library/python', '3.12')."""
    digest = None
    if "@" in ref:
        ref, digest = ref.split("@", 1)
    first = ref.split("/", 1)[0]
    if "/" in ref and ("." in first or ":" in first or first == "localhost"):
        host, rest = ref.split("/", 1)
    else:
        host, rest = "docker.io", ref
    tag = "latest"
    if ":" in rest.rsplit("/", 1)[-1]:
        rest, tag = rest.rsplit(":", 1)
    if host == "docker.io":
        host = "registry-1.docker.io"
        if "/" not in rest:
            rest = "library/" + rest
    return host, rest, digest or tag


class Registry:
    def __init__(self, host, repo, min_remaining=5, verbose=False):
        self.host, self.repo = host, repo
        self.base = f"https://{host}/v2/{repo}"
        self.token = None
        self.min_remaining = min_remaining
        self.verbose = verbose
        self.manifest_gets = 0
        self.ratelimit = None
        self.authenticated = False

    def _auth(self, www_auth):
        m = re.match(r"Bearer\s+(.*)", www_auth or "", re.I)
        if not m:
            raise RuntimeError(f"unsupported auth challenge: {www_auth!r}")
        params = dict(re.findall(r'(\w+)="([^"]*)"', m.group(1)))
        q = {"scope": f"repository:{self.repo}:pull"}
        if "service" in params:
            q["service"] = params["service"]
        url = params["realm"] + "?" + urllib.parse.urlencode(q)
        headers = {"User-Agent": USER_AGENT}
        if urllib.parse.urlsplit(url).netloc == "auth.docker.io":
            c = _creds.dockerhub()
            if c:
                headers["Authorization"] = _creds.basic_header(c)
                self.authenticated = True
        req = urllib.request.Request(url, headers=headers)
        body = json.load(_opener.open(req, timeout=60))
        self.token = body.get("token") or body.get("access_token")

    def _open(self, path, accept, method="GET"):
        for attempt in range(5):
            headers = {"Accept": accept, "User-Agent": USER_AGENT}
            if self.token:
                headers["Authorization"] = "Bearer " + self.token
            req = urllib.request.Request(self.base + path, headers=headers, method=method)
            try:
                resp = _opener.open(req, timeout=120)
            except urllib.error.HTTPError as e:
                if e.code == 401 and attempt < 2:
                    self._auth(e.headers.get("WWW-Authenticate"))
                    continue
                if e.code == 429:
                    raise RateLimited(f"{self.host}: HTTP 429 (rate limited)") from e
                if e.code in (500, 502, 503, 504) and attempt < 4:
                    time.sleep(2 ** attempt)
                    continue
                raise
            self._note_ratelimit(resp.headers)
            return resp
        raise RuntimeError(f"giving up on {path}")

    def _note_ratelimit(self, headers):
        rem = headers.get("ratelimit-remaining")
        if rem:
            self.ratelimit = rem
            remaining = int(rem.split(";")[0])
            if remaining < self.min_remaining:
                raise RateLimited(f"{self.host}: only {remaining} manifest pulls left ({rem})")

    def allowance(self, ref="latest"):
        """Pulls left now, read with a HEAD request (free on Docker Hub). None if not reported."""
        old, self.min_remaining = self.min_remaining, 0
        try:
            self._open("/manifests/" + ref, ACCEPT_MANIFEST, "HEAD")
        finally:
            self.min_remaining = old
        return int(self.ratelimit.split(";")[0]) if self.ratelimit else None

    def head_manifest(self, ref):
        """HEAD does not count against Docker Hub's pull limit."""
        resp = self._open("/manifests/" + ref, ACCEPT_MANIFEST, "HEAD")
        return resp.headers.get("Docker-Content-Digest"), resp.headers.get("Content-Type")

    def get_manifest(self, ref):
        self.manifest_gets += 1
        resp = self._open("/manifests/" + ref, ACCEPT_MANIFEST)
        data = resp.read()
        return json.loads(data), resp.headers.get("Docker-Content-Digest")

    def tags(self, limit=10000):
        out, path = [], f"/tags/list?n=1000"
        while path and len(out) < limit:
            resp = self._open(path, "application/json")
            out += json.loads(resp.read()).get("tags") or []
            link = resp.headers.get("Link", "")
            m = re.search(r"<([^>]+)>", link)
            path = m.group(1).split(f"/v2/{self.repo}", 1)[-1] if m else None
        return out

    def get_blob_json(self, digest):
        return json.loads(self._open("/blobs/" + digest, "*/*").read())

    def open_blob(self, digest):
        return self._open("/blobs/" + digest, "*/*")


def log(*a):
    print(*a, file=sys.stderr, flush=True)
