"""Unit tests for the ARM build attribute parser, using hand-built sections.

Run: python3 -E -s -m unittest discover -s tests
"""

import struct
import unittest

from armv6scan.elfarm import GO_BUILDINFO_MAGIC, armv6_verdict, parse_attributes, parse_go_buildinfo


def attrs_section(tags):
    """Build an .ARM.attributes section with one aeabi Tag_File block."""
    body = b""
    for tag, val in tags:
        body += bytes([tag])
        body += (val.encode() + b"\0") if isinstance(val, str) else bytes([val])
    file_block = b"\x01" + struct.pack("<I", 5 + len(body)) + body
    vendor = b"aeabi\0"
    sub = struct.pack("<I", 4 + len(vendor) + len(file_block)) + vendor + file_block
    return b"A" + sub


def verdict(tags):
    raw = parse_attributes(attrs_section(tags))
    return armv6_verdict({"machine": "arm", "class": 32, "_raw": raw})


class Verdicts(unittest.TestCase):
    def test_armv7_wheel_is_incompatible(self):
        # What markupsafe's musllinux armv7l wheel carries.
        v, why = verdict([(5, "7-A"), (6, 10), (7, ord("A")), (9, 2), (10, 4)])
        self.assertEqual(v, "incompatible")
        self.assertIn("Tag_CPU_arch=v7", why)

    def test_armv6kz_plain_is_compatible(self):
        v, _ = verdict([(5, "6KZ"), (6, 7), (8, 1), (9, 1), (10, 2)])
        self.assertEqual(v, "compatible")

    def test_armv6_with_runtime_thumb2_is_mixed(self):
        # Alpine's musl loader: v6KZ baseline, Thumb-2 marked.
        v, why = verdict([(5, "6KZ"), (6, 7), (9, 2), (10, 2)])
        self.assertEqual((v, why), ("mixed", ["Thumb-2"]))

    def test_v6t2_is_incompatible(self):
        v, _ = verdict([(6, 8)])
        self.assertEqual(v, "incompatible")

    def test_no_attributes_is_unknown(self):
        self.assertEqual(armv6_verdict({"machine": "arm", "class": 32, "_raw": None})[0], "unknown")

    def test_aarch64_is_wrong_arch(self):
        self.assertEqual(armv6_verdict({"machine": "aarch64", "class": 64})[0], "wrong-arch")


def go_blob(goarm):
    mod = f"path\texample.com/app\nbuild\tGOARCH=arm\nbuild\tGOARM={goarm}\n".encode()
    ver = b"go1.25.4"
    header = GO_BUILDINFO_MAGIC + b"\x04\x02" + b"\0" * 16
    return b"junk" + header + bytes([len(ver)]) + ver + bytes([len(mod)]) + mod


class GoBuildInfo(unittest.TestCase):
    def test_reads_version_and_goarm(self):
        go = parse_go_buildinfo(go_blob("6"))
        self.assertEqual((go["version"], go["goarm"], go["path"]), ("go1.25.4", "6", "example.com/app"))

    def test_goarm6_is_compatible(self):
        go = parse_go_buildinfo(go_blob("6"))
        self.assertEqual(armv6_verdict({"machine": "arm", "class": 32, "go": go})[0], "compatible")

    def test_goarm7_is_incompatible(self):
        go = parse_go_buildinfo(go_blob("7"))
        self.assertEqual(armv6_verdict({"machine": "arm", "class": 32, "go": go})[0], "incompatible")


if __name__ == "__main__":
    unittest.main()
