"""Rules for wrong-arch classes and status_v2 (armv6scan.enrich, analysis plan section 4)."""

import tempfile
import unittest

from armv6scan.enrich import ENRICH_CACHE, enrich
from armv6scan.scan import Cache


def elf(verdict, etype, machine="arm"):
    return {"t": "f", "elf": True, "verdict": verdict, "reasons": [], "info": {"type": etype, "machine": machine}}


def run(entries, files, chain):
    with tempfile.TemporaryDirectory() as d:
        c = Cache(d)
        import os
        os.makedirs(os.path.join(d, ENRICH_CACHE))
        c.put("manifests", "sha256:m", {"layers": [{"digest": "sha256:l1"}]})
        c.put("layers-v2", "sha256:l1", {"digest": "sha256:l1", "entries": entries, "whiteouts": [], "opaque": []})
        want = sorted(f["path"].lstrip("/") for f in files)
        c.put(ENRICH_CACHE, "sha256:l1", {"digest": "sha256:l1", "hashes": {p: "h" for p in want},
                                          "os_release": {}, "missing": []})
        res = {"armv6_digest": "sha256:m", "registry": "example.invalid", "repository": "x/y",
               "files": files, "startup_chain": chain}
        return enrich(res, c)


def flagged(path, verdict, machine="arm"):
    return {"path": "/" + path, "verdict": verdict, "machine": machine}


class EnrichRules(unittest.TestCase):
    def test_bundled_objects_do_not_count(self):
        entries = {"bin/app": elf("compatible", "exec"), "go/x_amd64.syso": elf("wrong-arch", "rel", "x86_64"),
                   "go/y_arm64.syso": elf("wrong-arch", "rel", "aarch64")}
        out = run(entries, [flagged("go/x_amd64.syso", "wrong-arch", "x86_64"),
                            flagged("go/y_arm64.syso", "wrong-arch", "aarch64")],
                  [{"path": "/bin/app", "verdict": "compatible"}])
        self.assertEqual(out["wrong_arch_class"], "none")
        self.assertEqual(out["status_v2"], "clean")

    def test_bundled_runnable_foreign_file(self):
        entries = {"bin/app": elf("compatible", "exec"), "bin/lib.so": elf("compatible", "dyn"),
                   "tools/x86tool": elf("wrong-arch", "exec", "x86_64")}
        out = run(entries, [flagged("tools/x86tool", "wrong-arch", "x86_64")],
                  [{"path": "/bin/app", "verdict": "compatible"}])
        self.assertEqual(out["wrong_arch_class"], "bundled")
        self.assertEqual(out["status_v2"], "clean")

    def test_mislabeled_by_majority(self):
        entries = {"bin/a": elf("wrong-arch", "exec", "x86_64"), "bin/b": elf("wrong-arch", "dyn", "x86_64"),
                   "bin/c": elf("compatible", "exec")}
        out = run(entries, [flagged("bin/a", "wrong-arch", "x86_64"), flagged("bin/b", "wrong-arch", "x86_64")],
                  [{"path": "/bin/c", "verdict": "compatible"}])
        self.assertEqual(out["wrong_arch_class"], "mislabeled")
        self.assertEqual(out["status_v2"], "broken-at-start")

    def test_mislabeled_by_entrypoint(self):
        entries = {"bin/a": elf("wrong-arch", "exec", "aarch64"), "bin/b": elf("compatible", "exec"),
                   "bin/c": elf("compatible", "dyn")}
        out = run(entries, [flagged("bin/a", "wrong-arch", "aarch64")], [{"path": "/bin/a", "verdict": "wrong-arch"}])
        self.assertEqual(out["wrong_arch_class"], "mislabeled")

    def test_incompatible_object_file_does_not_count(self):
        entries = {"bin/app": elf("compatible", "exec"), "lib/x.o": elf("incompatible", "rel")}
        out = run(entries, [flagged("lib/x.o", "incompatible")], [{"path": "/bin/app", "verdict": "compatible"}])
        self.assertEqual(out["status_v2"], "clean")

    def test_incompatible_library_is_broken_on_use(self):
        entries = {"bin/app": elf("compatible", "exec"), "lib/x.so": elf("incompatible", "dyn")}
        out = run(entries, [flagged("lib/x.so", "incompatible")], [{"path": "/bin/app", "verdict": "compatible"}])
        self.assertEqual(out["status_v2"], "broken-on-use")
        self.assertEqual(out["files"][0]["sha256"], "h")

    def test_firmware_does_not_count(self):
        entries = {"bin/app": elf("compatible", "exec"),
                   "usr/lib/firmware/x/a.img": elf("incompatible", "exec"),
                   "usr/lib/firmware/y/b.bin": elf("wrong-arch", "exec", "x86"),
                   "usr/lib/firmware/y/c.bin": elf("wrong-arch", "exec", "x86")}
        out = run(entries, [flagged("usr/lib/firmware/x/a.img", "incompatible"),
                            flagged("usr/lib/firmware/y/b.bin", "wrong-arch", "x86"),
                            flagged("usr/lib/firmware/y/c.bin", "wrong-arch", "x86")],
                  [{"path": "/bin/app", "verdict": "compatible"}])
        self.assertEqual(out["wrong_arch_class"], "none")
        self.assertEqual(out["status_v2"], "clean")


if __name__ == "__main__":
    unittest.main()
