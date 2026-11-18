#!/usr/bin/env python3
"""Write lab/outreach/disclosure-drafts.md from the study's records (nothing is sent).

    python3 -E -s lab/outreach/make-drafts.py > lab/outreach/disclosure-drafts.md

Facts per image come from the T11 list and runs (P2 and P4) and the tier 1 scan
records (results/tier1-enriched/). Targets, the skipped images, and the
NetAlertX comment follow lab/outreach/disclosure-plan.md. The evidence is inline
(decision in chat: "Evidence inline"), since the study's repository is not public.
"""

import collections
import glob
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
LAB = os.path.dirname(HERE)
ROOT = os.path.dirname(LAB)

TARGETS = {1: "olareg/olareg", 2: "theohbrothers/docker-terraform", 3: "GitLab: slxh/matrix/alertmanager_matrix",
           4: "theohbrothers/docker-kubectl", 5: "kjanat/chatlogger-api-go", 6: "0xJacky/nginx-ui", 7: "sentriz/gonic",
           8: "manbearwiz/youtube-dl-server", 9: "AlexxIT/go2rtc", 10: "storj/edge", 11: "regclient/regclient",
           12: "storj/gateway-st", 13: "digitalis-io/vals-operator", 14: "bl4ko/netbox-ssot",
           16: "netalertx/NetAlertX (comment on open issue #1694)", 17: "msroest/sabnzbd_exporter",
           18: "infinityofspace/certbot_dns_duckdns", 19: "certbot/certbot", 20: "a1ex4/ownfoil", 21: "qd-today/qd",
           22: "hashicorp/vault-csi-provider", 23: "hashicorp/envconsul",
           24: "hashicorp/boundary (archived: channel to find)", 26: "hashicorp/boundary (archived: channel to find)",
           25: "vgist/dockerfiles", 27: "hashicorp/terraform-mcp-server", 28: "hashicorp/consul-ecs",
           29: "hashicorp/packer", 30: "hashicorp/consul", 34: "P3TERX/Aria2-Pro-Docker",
           65: "lpsm-dev/docker-crypto-miner"}
SKIPPED = {15: "portainer/pause", 64: "nriver/trilium-cn", 66: "bonukai/mediatracker"}
BOARD = ("Raspberry Pi Zero W Rev 1.1 (ARM1176JZF-S, ARMv6), Raspberry Pi OS 13 (trixie), "
         "kernel 6.18.60+rpt-rpi-v6, Docker 26.1.5")
SIG = {4: "killed by SIGILL (illegal instruction)", 11: "killed by SIGSEGV (segmentation fault)"}

NETALERTX = """> I can reproduce this on a Raspberry Pi Zero W (ARMv6) with
> `ghcr.io/jokob-sk/netalertx-dev:26.10.28` (arm/v6 manifest
> `{digest}`), 5 of 5 runs, under Docker's default settings. The cause I
> found: `/usr/bin/python3.14` in the image carries file capabilities
> (`cap_net_admin,cap_net_raw` with the effective bit set; the layer's
> `security.capability` is `0100000200300000003000000000000000000000`).
> Docker's default capability set has no `NET_ADMIN`, so the kernel refuses to
> exec it ("Operation not permitted"). Under QEMU on an x86 build machine this
> does not happen, since binfmt without the `C` flag never applies the file's
> capabilities.
>
> A second problem is behind it on arm/v6: 32 compiled Python modules in the
> image come from `musllinux_*_armv7l` wheels (for example
> `aiohttp/_http_parser.cpython-314-arm-linux-musleabihf.so`, `readelf -A`:
> `Tag_CPU_arch: v7`). Those need ARMv7. Under QEMU's arm1176 (ARMv6) model,
> `/opt/venv/bin/python3 -c "import aiohttp._http_parser"` is killed by SIGILL.
> So on a Pi Zero, fixing the capabilities alone would probably lead to
> "Illegal instruction". The same holds for `ghcr.io/jokob-sk/netalertx:latest`
> (32 such modules, checked 2026-11-18).
>
> Likely fixes (**to verify** against your build): set the capabilities on the
> tools that need them rather than on the Python interpreter, or document
> `cap_add: [NET_ADMIN, NET_RAW]`; and install the compiled packages from source
> on arm/v6 (`PIP_NO_BINARY` when `TARGETVARIANT=v6`), or drop `linux/arm/v6`.
>
> How I tested: {board}; `docker run --rm --init --network none --platform
> linux/arm/v6 <image>@<digest>`, 5 runs. Board: exit 126 at startup, and
> `exec /opt/venv/bin/python3 failed: Operation not permitted` for the import."""


def runs(paths):
    d = collections.defaultdict(lambda: collections.defaultdict(set))
    for p in paths:
        for ln in open(p):
            r = json.loads(ln)
            d[r["ref"]][r["test"]].add(r["signal"] if r["signal"] else (r["exit_code"], r["stopped_at_limit"]))
    return d


def cause(f):
    if (f.get("go") or {}).get("goarm") == "7":
        return ("a Go binary built with `GOARM=7` (ARMv7)", "`go version -m` on it shows `GOARM=7`",
                "build it with `GOARM=6` for `linux/arm/v6` (for example from `TARGETVARIANT`), or drop `linux/arm/v6`")
    if f.get("wheel_tags"):
        return (f"a compiled Python module from a wheel tagged `{f['wheel_tags'][0]}` (ARMv7)",
                "`readelf -A` on it shows `Tag_CPU_arch: v7`",
                "install the affected packages from source on arm/v6 (for example `PIP_NO_BINARY=<package>` when "
                "`TARGETVARIANT=v6`), or drop `linux/arm/v6`")
    return (f"compiled for ARMv7 ({', '.join(f.get('reasons', []))})", "`readelf -A` on it shows `Tag_CPU_arch: v7`",
            "compile it for ARMv6 in the arm/v6 build, or drop `linux/arm/v6`")


def main():
    rows = json.load(open(os.path.join(LAB, "validation", "t11-list.json")))["images"]
    p4 = runs([os.path.join(LAB, "runs", "2026-11-18-t11-P4-1", "runs.jsonl")])
    p2 = runs([os.path.join(LAB, "runs", f"2026-11-17-t11-P2-{i}", "runs.jsonl") for i in (1, 2, 3)])
    enr = {}
    for p in glob.glob(os.path.join(ROOT, "results", "tier1-enriched", "*.json")):
        d = json.load(open(p))
        enr[d["ref"]] = d
    by = collections.defaultdict(list)
    for n, t in TARGETS.items():
        by[t].append(n)
    out = ["# Disclosure drafts: NOT SENT", "",
           "Generated by `lab/outreach/make-drafts.py` from the T11 records and the tier 1 scan. Evidence is inline. "
           "Before any is sent: the fix marked **to verify** is checked against the project's build files, "
           "`<date>` is set, and the study owner says yes in chat. No message for "
           + ", ".join(f"{n} `{r}`" for n, r in SKIPPED.items()) + ": their `:latest` no longer has `linux/arm/v6`.", ""]
    for t, ns in by.items():
        out += [f"## {t}", ""]
        if t.startswith("netalertx"):
            out += ["**Comment on #1694**:", "", NETALERTX.format(digest=rows[15]["armv6_digest"], board=BOARD), ""]
            continue
        out += ["**Title:** `linux/arm/v6` image crashes on Raspberry Pi Zero W (ARMv6)", "",
                "> Hi! I'm running a study of container images published for `linux/arm/v6` (Raspberry Pi Zero,",
                "> Zero W, Pi 1), testing them on a real Pi Zero W.", ">"]
        fixes, how = [], []
        for n in ns:
            row = rows[n - 1]
            ref = row["ref"]
            name = ref.split("@")[0]
            image = name.rsplit(":", 1)[0] + "@" + row["armv6_digest"]
            bad = [f for f in enr.get(ref, {}).get("files", [])
                   if f.get("verdict") == "incompatible" and f.get("elf_type") in ("exec", "dyn")]
            t2 = row.get("t2") or {}
            f = next((b for b in bad if b["path"] == t2.get("file")), bad[0] if bad else {})
            what, check, fix = cause(f)
            fixes.append(fix)
            t1 = p4[ref].get("T1", set())
            t1sig = next((s for s in t1 if isinstance(s, int)), None)
            if t1sig:
                res = f"starting the image is {SIG[t1sig]}"
                cmd, p2cmd = "", ""
            else:
                t2sig = next(s for s in p4[ref]["T2"] if isinstance(s, int))
                state = "starts" if any(s[1] for s in t1) else "exits before it loads that file"
                res = f"the image {state}, but `{' '.join(t2['argv'])}` is {SIG[t2sig]}"
                cmd = " " + " ".join(f'"{a}"' if " " in a else a for a in t2["argv"])
            if t1sig and "T2" in p4[ref]:
                t2sig = next(s for s in p4[ref]["T2"] if isinstance(s, int))
                res += f", and so is `{' '.join(t2['argv'])}`" if t2sig == t1sig else \
                    f"; `{' '.join(t2['argv'])}` is {SIG[t2sig]}"
            many = f", one of {len(bad)} such files" if len(bad) > 1 else ""
            out += [f"> **`{name}`** (arm/v6 manifest `{row['armv6_digest']}`): `{f.get('path')}` is {what}{many}. "
                    f"On a Raspberry Pi Zero W, {res}, in 5 of 5 runs.", ">"]
            ent = "" if not cmd else f" --entrypoint {t2['argv'][0]}"
            args = "" if not cmd else " " + " ".join(f'"{a}"' if " " in a else a for a in t2["argv"][1:])
            how.append(f">   - `{name}`: `docker run --rm --init --network none --platform linux/arm/v6{ent} "
                       f"{image}{args}`; {check}.")
        out += ["> Under QEMU's default CPU, which is ARMv7, the same image runs, which is likely why CI does not",
                "> catch this.", ">",
                f"> A likely fix (**to verify** against your build): {fixes[0]}.", ">",
                "> How I tested, so you can check it:", f">   - Board: {BOARD}; 5 runs each."]
        out += how
        out += [">   - Without a Pi: on an x86 machine with QEMU binfmt, the same command with "
                "`-e QEMU_CPU=arm1176` (QEMU's ARMv6 model) is killed by SIGILL; without it, it runs.", ">",
                "> I plan to publish the study on <date>, and it may name affected images; I'd like to say whether",
                "> this one is fixed by then. No reply is needed. I'm happy to test a new build on the board.", ""]
        assert all(4 in (p2[rows[n - 1]["ref"]].get("T1", set()) | p2[rows[n - 1]["ref"]].get("T2", set()))
                   for n in ns), f"P2 reproducer claim not supported for {t}"
    print("\n".join(out))


if __name__ == "__main__":
    main()
