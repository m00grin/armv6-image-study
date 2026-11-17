"""Read ELF headers and ARM build attributes without running anything.

The ARM build attributes format is defined in "Addenda to, and Errata in, the
ABI for the Arm Architecture" (Arm IHI 0045), section "Build attributes".
Only the file-scope attributes of the "aeabi" vendor subsection are used.
"""

import struct

ELF_MAGIC = b"\x7fELF"

EM_NAMES = {3: "x86", 40: "arm", 62: "x86_64", 183: "aarch64", 243: "riscv"}
ET_NAMES = {1: "rel", 2: "exec", 3: "dyn", 4: "core"}
SHT_ARM_ATTRIBUTES = 0x70000003
PT_INTERP = 3

# Tag_CPU_arch (tag 6) values.
CPU_ARCH = {
    0: "pre-v4", 1: "v4", 2: "v4T", 3: "v5T", 4: "v5TE", 5: "v5TEJ", 6: "v6",
    7: "v6KZ", 8: "v6T2", 9: "v6K", 10: "v7", 11: "v6-M", 12: "v6S-M",
    13: "v7E-M", 14: "v8-A", 15: "v8-R", 16: "v8-M.base", 17: "v8-M.main",
    18: "v8.1-M.main", 19: "v9-A",
}
# Architectures an ARM1176JZF-S (Pi Zero, Zero W, Pi 1; ARMv6KZ) can run.
ARMV6_OK_ARCH = {0, 1, 2, 3, 4, 5, 6, 7, 9}

# Tag_FP_arch (tag 10) values. The Pi Zero has VFPv2.
FP_ARCH = {
    0: "none", 1: "VFPv1", 2: "VFPv2", 3: "VFPv3", 4: "VFPv3-D16", 5: "VFPv4",
    6: "VFPv4-D16", 7: "ARMv8-FP", 8: "ARMv8-FP-D16",
}
# Tag_Advanced_SIMD_arch (tag 12) values. The Pi Zero has no NEON.
SIMD_ARCH = {0: "none", 1: "NEONv1", 2: "NEONv2", 3: "ARMv8-AdvSIMD", 4: "ARMv8.1-AdvSIMD"}
# Tag_THUMB_ISA_use (tag 9): 2 means Thumb-2, which ARMv6KZ lacks.
THUMB_ISA = {0: "none", 1: "thumb1", 2: "thumb2", 3: "per-arch"}

TAG_CPU_NAME = 5
TAG_CPU_ARCH = 6
TAG_CPU_ARCH_PROFILE = 7
TAG_THUMB_ISA_USE = 9
TAG_FP_ARCH = 10
TAG_ADV_SIMD_ARCH = 12


def _uleb(buf, pos):
    result = shift = 0
    while True:
        b = buf[pos]
        pos += 1
        result |= (b & 0x7F) << shift
        if not b & 0x80:
            return result, pos
        shift += 7


def _ntbs(buf, pos):
    end = buf.index(b"\0", pos)
    return buf[pos:end].decode("latin-1"), end + 1


def parse_attributes(sec):
    """Return {tag: value} for the file-scope aeabi attributes, or None."""
    if not sec or sec[0:1] != b"A":
        return None
    pos = 1
    out = None
    while pos + 4 <= len(sec):
        (sub_len,) = struct.unpack_from("<I", sec, pos)
        if sub_len < 5:
            break
        sub_end = pos + sub_len
        vendor, p = _ntbs(sec, pos + 4)
        if vendor == "aeabi":
            out = {} if out is None else out
            while p + 5 <= sub_end:
                kind = sec[p]
                (size,) = struct.unpack_from("<I", sec, p + 1)
                if size < 5:
                    break
                block_end = p + size
                if kind == 1:  # Tag_File
                    _parse_tags(sec, p + 5, block_end, out)
                p = block_end
        pos = sub_end
    return out


def _parse_tags(buf, pos, end, out):
    while pos < end:
        tag, pos = _uleb(buf, pos)
        if tag in (4, 5, 67) or (tag > 32 and tag % 2 == 1):
            val, pos = _ntbs(buf, pos)
        elif tag == 32:  # Tag_compatibility: ULEB flag then a string
            _, pos = _uleb(buf, pos)
            val, pos = _ntbs(buf, pos)
        else:
            val, pos = _uleb(buf, pos)
        out[tag] = val


GO_BUILDINFO_MAGIC = b"\xff Go buildinf:"


def _varint(buf, pos):
    return _uleb(buf, pos)


def parse_go_buildinfo(data):
    """Read Go's embedded build info (what `go version -m` prints).

    Go 1.18 and later store the Go version and module/build settings as
    length-prefixed strings right after a 32-byte header that starts with
    GO_BUILDINFO_MAGIC. Older Go stores pointers instead; for those only the
    presence of Go is reported.
    """
    at = data.find(GO_BUILDINFO_MAGIC)
    if at < 0:
        return None
    out = {"go": True}
    flags = data[at + 15] if at + 16 <= len(data) else 0
    if not flags & 2:
        out["format"] = "pre-1.18"
        return out
    try:
        pos = at + 32
        n, pos = _varint(data, pos)
        out["version"] = data[pos:pos + n].decode("latin-1")
        pos += n
        n, pos = _varint(data, pos)
        mod = data[pos:pos + n].decode("latin-1", "replace")
    except IndexError:
        return out
    for line in mod.splitlines():
        parts = line.split("\t")
        if len(parts) >= 2 and parts[0] == "build" and "=" in parts[1]:
            k, v = parts[1].split("=", 1)
            if k in ("GOARCH", "GOARM", "GOOS", "CGO_ENABLED", "-compiler"):
                out[k.lstrip("-").lower()] = v
        elif len(parts) >= 2 and parts[0].endswith("path"):  # first line follows a binary sentinel
            out["path"] = parts[1]
    return out


def parse_elf(data):
    """Return a dict describing an ELF file, or None if it is not ELF."""
    if data[:4] != ELF_MAGIC or len(data) < 52:
        return None
    ei_class, ei_data = data[4], data[5]
    end = "<" if ei_data == 1 else ">"
    info = {"class": 64 if ei_class == 2 else 32}
    try:
        if ei_class == 1:
            e_type, e_machine, _, _, e_phoff, e_shoff, e_flags, _, e_phentsize, e_phnum, e_shentsize, e_shnum, _ = \
                struct.unpack_from(end + "HHIIIIIHHHHHH", data, 16)
        else:
            e_type, e_machine, _, _, e_phoff, e_shoff, e_flags, _, e_phentsize, e_phnum, e_shentsize, e_shnum, _ = \
                struct.unpack_from(end + "HHIQQQIHHHHHH", data, 16)
    except struct.error:
        info["error"] = "truncated header"
        return info
    info["type"] = ET_NAMES.get(e_type, str(e_type))
    info["machine"] = EM_NAMES.get(e_machine, str(e_machine))
    info["flags"] = e_flags
    if e_machine == 40:
        info["float_abi"] = "hard" if e_flags & 0x400 else ("soft" if e_flags & 0x200 else "unspecified")

    # Program headers: find the dynamic loader path (PT_INTERP).
    try:
        for i in range(e_phnum):
            off = e_phoff + i * e_phentsize
            if ei_class == 1:
                p_type, p_offset, _, _, p_filesz = struct.unpack_from(end + "IIIII", data, off)
            else:
                p_type, _, p_offset, _, _, p_filesz = struct.unpack_from(end + "IIQQQQ", data, off)
            if p_type == PT_INTERP:
                info["interp"] = data[p_offset:p_offset + p_filesz].rstrip(b"\0").decode("latin-1")
    except struct.error:
        info["error"] = "bad program headers"

    go = parse_go_buildinfo(data)
    if go:
        info["go"] = go

    if e_machine != 40 or ei_class != 1:
        return info

    # Section headers: find SHT_ARM_ATTRIBUTES.
    attrs = None
    try:
        for i in range(e_shnum):
            off = e_shoff + i * e_shentsize
            _, sh_type, _, _, sh_offset, sh_size = struct.unpack_from(end + "IIIIII", data, off)
            if sh_type == SHT_ARM_ATTRIBUTES:
                attrs = parse_attributes(data[sh_offset:sh_offset + sh_size])
                break
    except (struct.error, IndexError, ValueError):
        info["error"] = "bad section headers"
    if attrs is not None:
        info["attrs"] = {
            "cpu_name": attrs.get(TAG_CPU_NAME),
            "cpu_arch": CPU_ARCH.get(attrs.get(TAG_CPU_ARCH), attrs.get(TAG_CPU_ARCH)),
            "profile": chr(attrs[TAG_CPU_ARCH_PROFILE]) if attrs.get(TAG_CPU_ARCH_PROFILE) else None,
            "thumb": THUMB_ISA.get(attrs.get(TAG_THUMB_ISA_USE), attrs.get(TAG_THUMB_ISA_USE)),
            "fp": FP_ARCH.get(attrs.get(TAG_FP_ARCH), attrs.get(TAG_FP_ARCH)),
            "simd": SIMD_ARCH.get(attrs.get(TAG_ADV_SIMD_ARCH), attrs.get(TAG_ADV_SIMD_ARCH)),
        }
        info["_raw"] = attrs
    return info


def armv6_verdict(info):
    """Classify an ELF for an ARMv6KZ + VFPv2 CPU (Raspberry Pi Zero / 1).

    Returns (verdict, reasons) where verdict is one of:

    incompatible  Tag_CPU_arch is newer than ARMv6KZ (v6T2, v7, v8, ...). The
                  compiler's baseline needs a newer CPU, so ordinary code paths
                  use instructions the Pi Zero lacks.
    mixed         Baseline is ARMv6 or older, but the file also contains code
                  marked Thumb-2, NEON, or VFPv3+. That is the pattern of code
                  chosen at run time by CPU feature checks (musl's own loader
                  does this), so it is reported but not counted as broken.
    compatible    Baseline ARMv6 or older, no newer features marked.
    unknown       No build attributes to judge by.
    wrong-arch    Not a 32-bit ARM ELF at all.
    """
    if info.get("machine") != "arm" or info.get("class") != 32:
        return "wrong-arch", [f"machine={info.get('machine')} class={info.get('class')}"]
    raw = info.get("_raw")
    go = info.get("go") or {}
    goarm = go.get("goarm")
    if goarm:
        # GOARM is "5", "6", or "7", optionally with ",softfloat" or ",hardfloat".
        level = goarm.split(",")[0]
        if level.isdigit() and int(level) >= 7:
            return "incompatible", [f"GOARM={goarm}"]
        if raw is None:
            return "compatible", [f"GOARM={goarm}"]
    if raw is None:
        if go:
            return "unknown", ["Go binary without GOARM in build info"]
        return "unknown", ["no .ARM.attributes section"]
    extras = []
    if raw.get(TAG_THUMB_ISA_USE) == 2:
        extras.append("Thumb-2")
    if raw.get(TAG_FP_ARCH, 0) > 2:
        extras.append(f"Tag_FP_arch={FP_ARCH.get(raw[TAG_FP_ARCH], raw[TAG_FP_ARCH])}")
    if raw.get(TAG_ADV_SIMD_ARCH, 0) > 0:
        extras.append(f"NEON={SIMD_ARCH.get(raw[TAG_ADV_SIMD_ARCH], raw[TAG_ADV_SIMD_ARCH])}")
    arch = raw.get(TAG_CPU_ARCH)
    if arch is None:
        return "unknown", ["attributes present but no Tag_CPU_arch"] + extras
    if arch not in ARMV6_OK_ARCH:
        return "incompatible", [f"Tag_CPU_arch={CPU_ARCH.get(arch, arch)}"] + extras
    if extras:
        return "mixed", extras
    return "compatible", []
