#!/usr/bin/env python3
"""Write lab/outreach/disclosure-drafts.md from the study's records (nothing is sent).

    python3 -E -s lab/outreach/make-drafts.py > lab/outreach/disclosure-drafts.md

Facts per image come from the T11 list and runs (P2 and P4) and the tier 1 scan
records (results/tier1-enriched/). Targets, the skipped images, and the
NetAlertX comment follow lab/outreach/disclosure-plan.md. The evidence is inline
(decision in chat: "Evidence inline"), since the study's repository is not public.
"""

import collections
import sys
import glob
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
LAB = os.path.dirname(HERE)
ROOT = os.path.dirname(LAB)

HC = "hashicorp/actions-docker-build (one issue for 6 HashiCorp images)"
TARGETS = {1: "olareg/olareg", 2: "theohbrothers/docker-terraform", 3: "silkeh/alertmanager_matrix (GitHub mirror of gitlab.com/slxh/matrix/alertmanager_matrix)",
           4: "theohbrothers/docker-kubectl", 5: "kjanat/chatlogger-api-go", 6: "0xJacky/nginx-ui", 7: "sentriz/gonic",
           8: "manbearwiz/youtube-dl-server", 9: "AlexxIT/go2rtc", 10: "storj/edge", 11: "regclient/regclient",
           12: "storj/gateway-st", 13: "digitalis-io/vals-operator", 14: "bl4ko/netbox-ssot",
           16: "netalertx/NetAlertX (comment on open issue #1694, where the maintainer asks about ARMv6)", 17: "msroest/sabnzbd_exporter",
           18: "infinityofspace/certbot_dns_duckdns", 19: "certbot/certbot", 20: "a1ex4/ownfoil", 21: "qd-today/qd",
           22: HC, 23: HC,
           24: None, 26: None,
           25: "vgist/dockerfiles", 27: HC, 28: HC,
           29: HC, 30: HC, 34: "P3TERX/Aria2-Pro-Docker",
           65: "lpsm-dev/docker-crypto-miner"}
SKIPPED = {15: "portainer/pause", 64: "nriver/trilium-cn", 66: "bonukai/mediatracker",
           24: "hashicorppreview/boundary", 26: "hashicorp/boundary"}
BOARD = ("Raspberry Pi Zero W Rev 1.1 (ARM1176JZF-S, ARMv6), Raspberry Pi OS 13 (trixie), "
         "kernel 6.18.60+rpt-rpi-v6, Docker 26.1.5")
SIG = {4: "killed by SIGILL (illegal instruction)", 11: "killed by SIGSEGV (segmentation fault)"}

NETALERTX = """> On "my current suspicion is an ARMv6/Python or dependency compatibility
> issue": I can confirm that, with data from a Raspberry Pi Zero W (ARMv6), in
> case it helps.
>
> In `ghcr.io/jokob-sk/netalertx-dev:26.10.28` (arm/v6 manifest
> `{digest}`), 32 compiled Python modules come from `musllinux_*_armv7l`
> wheels, so they are built for ARMv7 (`readelf -A` shows `Tag_CPU_arch: v7`):
> aiohttp, charset-normalizer, frozenlist, markupsafe, multidict, propcache,
> pydantic-core, yarl, and zeroconf. `ghcr.io/jokob-sk/netalertx:latest` has
> the same 32 (checked 2026-11-18). pip installs them because the arm/v6 image
> is built under QEMU's default CPU, which reports `armv7l`.
>
> On the real ARM1176 (Pi Zero, Zero W, Pi 1), ARMv7 Thumb-2 code often does not
> stop with "Illegal instruction": the CPU reads it as different, older
> instructions and runs on until it crashes, usually with a segmentation fault.
> That fits the segfault in `python3 -m server` and the mixed exit codes above.
>
> You can reproduce it without ARMv6 hardware, on an x86 machine with QEMU
> binfmt:
> `docker run --rm --platform linux/arm/v6 -e QEMU_CPU=arm1176 --entrypoint /opt/venv/bin/python3 ghcr.io/jokob-sk/netalertx-dev@{digest} -c "import aiohttp._http_parser"`
> is killed by SIGILL (QEMU's ARMv6 model traps where the real CPU segfaults);
> without `-e QEMU_CPU=arm1176` it runs.
>
> A likely fix: on arm/v6 only, have pip build these packages from source, for
> example `PIP_NO_BINARY=aiohttp,charset-normalizer,frozenlist,markupsafe,multidict,propcache,pydantic-core,yarl,zeroconf`
> when `TARGETVARIANT=v6` (pydantic-core needs Rust to build). Or drop
> `linux/arm/v6` from the platform list. I'm happy to test a new arm/v6 build on
> the board.
>
> What I saw myself: on the board ({board}), with Docker's default
> capabilities, the image stops earlier, at exit 126 (the capability issue
> above), 5 of 5 runs, so I have not seen the segfault itself. The ARMv7
> modules come from reading the image's files, and the SIGILL from the QEMU
> run above. (I'm running a study of `linux/arm/v6`
> images; this is one of the images it checks.)"""


FIXES = {HC: "the product workflows (for example `hashicorp/packer` and `hashicorp/envconsul`, `.github/workflows/build.yml`) build the `arm` binary with `goarch: arm` and no `GOARM`. Cross-compiled, Go then defaults to `GOARM=7` (`go help environment`). This action's `arm_version` input defaults to `\"6\"`, so the image is published as `linux/arm/v6` with an ARMv7 binary inside. Either building the `arm` binaries with `GOARM=6`, or passing `arm_version: \"7\"` so the image is labeled `linux/arm/v7` (Docker on an ARMv6 board then refuses it instead of crashing), would fix it. In `hashicorp/consul`, `.github/workflows/build-distros.yml` already builds a `GOARM=6` binary, but it is not the one in the image", 'olareg/olareg': "the Dockerfile cross-compiles from `$BUILDPLATFORM` with `GOARCH=${TARGETARCH}` and no `GOARM`, and Go's cross-compiler then defaults to `GOARM=7` (`go help environment`). Adding `ARG TARGETVARIANT` and `GOARM=${TARGETVARIANT#v}` to the build step gives `GOARM=6` for `linux/arm/v6` (and 7 for `linux/arm/v7`)", 'regclient/regclient': "the Dockerfile cross-compiles from `$BUILDPLATFORM` with `GOARCH=${TARGETARCH}` and no `GOARM`, and Go's cross-compiler then defaults to `GOARM=7` (`go help environment`). Adding `ARG TARGETVARIANT` and `GOARM=${TARGETVARIANT#v}` to the build step gives `GOARM=6` for `linux/arm/v6` (and 7 for `linux/arm/v7`)", 'kjanat/chatlogger-api-go': "the Dockerfile cross-compiles from `$BUILDPLATFORM` with `GOARCH=${TARGETARCH}` and no `GOARM`, and Go's cross-compiler then defaults to `GOARM=7` (`go help environment`). Adding `ARG TARGETVARIANT` and `GOARM=${TARGETVARIANT#v}` to the build step gives `GOARM=6` for `linux/arm/v6` (and 7 for `linux/arm/v7`)", 'sentriz/gonic': "the Dockerfile cross-compiles from `$BUILDPLATFORM` with `GOARCH=${TARGETARCH}` and no `GOARM`, and Go's cross-compiler then defaults to `GOARM=7` (`go help environment`). Adding `ARG TARGETVARIANT` and `GOARM=${TARGETVARIANT#v}` to the build step gives `GOARM=6` for `linux/arm/v6` (and 7 for `linux/arm/v7`)", 'AlexxIT/go2rtc': "the Dockerfile cross-compiles from `$BUILDPLATFORM` with `GOARCH=${TARGETARCH}` and no `GOARM`, and Go's cross-compiler then defaults to `GOARM=7` (`go help environment`). Adding `ARG TARGETVARIANT` and `GOARM=${TARGETVARIANT#v}` to the build step gives `GOARM=6` for `linux/arm/v6` (and 7 for `linux/arm/v7`)", 'digitalis-io/vals-operator': "the Dockerfile cross-compiles from `$BUILDPLATFORM` with `GOARCH=${TARGETARCH}` and no `GOARM`, and Go's cross-compiler then defaults to `GOARM=7` (`go help environment`). Adding `ARG TARGETVARIANT` and `GOARM=${TARGETVARIANT#v}` to the build step gives `GOARM=6` for `linux/arm/v6` (and 7 for `linux/arm/v7`)", 'vgist/dockerfiles': "the Dockerfile cross-compiles from `$BUILDPLATFORM` with `GOARCH=${TARGETARCH}` and no `GOARM`, and Go's cross-compiler then defaults to `GOARM=7` (`go help environment`). Adding `ARG TARGETVARIANT` and `GOARM=${TARGETVARIANT#v}` to the build step gives `GOARM=6` for `linux/arm/v6` (and 7 for `linux/arm/v7`)", 'GitLab: slxh/matrix/alertmanager_matrix': "the Dockerfile cross-compiles from `$BUILDPLATFORM` with `GOARCH=${TARGETARCH}` and no `GOARM`, and Go's cross-compiler then defaults to `GOARM=7` (`go help environment`). Adding `ARG TARGETVARIANT` and `GOARM=${TARGETVARIANT#v}` to the build step gives `GOARM=6` for `linux/arm/v6` (and 7 for `linux/arm/v7`)", 'theohbrothers/docker-terraform': 'the image downloads the upstream `linux_arm` release binary for `linux/arm/v6` (the `armhf` mapping in `generate/functions/Generate-DownloadBinary.ps1`), and that binary is built with `GOARM=7`, so it cannot run on ARMv6. Unless upstream publishes an ARMv6 build, dropping `linux/arm/v6` is probably the honest fix', 'theohbrothers/docker-kubectl': 'the image downloads the upstream `linux_arm` release binary for `linux/arm/v6` (the `armhf` mapping in `generate/functions/Generate-DownloadBinary.ps1`), and that binary is built with `GOARM=7`, so it cannot run on ARMv6. Unless upstream publishes an ARMv6 build, dropping `linux/arm/v6` is probably the honest fix', '0xJacky/nginx-ui': 'your own `nginx-ui` binaries are fine (the workflow builds `GOARM` 7, 6, and 5 and copies the matching one). The flagged files are s6-overlay\'s: the Dockerfile maps `arm/v6` to `S6_ARCH="arm"`, which is s6-overlay\'s ARMv7 build. s6-overlay\'s README lists `armhf` as the build for `arm/v6` (Raspberry Pi 1)', 'storj/edge': 'the `Makefile` builds the `arm32v6` image with `--build-arg=GOARCH=arm`, and the binary in the published image reports `GOARM=7`. `scripts/integration_tests_build_image.sh` passes `GOARM=6`, so the published image seems to come from a build path that does not; setting `GOARM=6` for the arm32v6 binary there would fix it (**to verify**: which pipeline builds the published binary)', 'storj/gateway-st': 'the `Makefile` builds the `arm32v6` image with `--build-arg=GOARCH=arm`, and the binary in the published image reports `GOARM=7`. `scripts/build-image.sh` passes `GOARM=6`, so the published image seems to come from a build path that does not; setting `GOARM=6` for the arm32v6 binary there would fix it (**to verify**: which pipeline builds the published binary)', 'bl4ko/netbox-ssot': "the image's binary is built with `GOARM=7`; `.goreleaser.yaml` has a `goarm` list, so the arm/v6 image probably copies the `GOARM=7` build. Copying the `GOARM=6` build for `linux/arm/v6` would fix it (**to verify** against `cd.yml`)", 'manbearwiz/youtube-dl-server': "pip, run under QEMU's default (ARMv7) CPU at build time, installs `armv7l` wheels for `charset-normalizer`, `markupsafe`, and `websockets`. Setting `PIP_NO_BINARY=charset-normalizer,markupsafe,websockets` when `TARGETVARIANT=v6` builds them from source for ARMv6 (the image already installs `gcc`)", 'msroest/sabnzbd_exporter': "pip, run under QEMU's default (ARMv7) CPU at build time, installs the `armv7l` wheel of `charset-normalizer`. Setting `PIP_NO_BINARY=charset-normalizer` for `linux/arm/v6` builds it from source for ARMv6 (needs a compiler in the build stage)", 'infinityofspace/certbot_dns_duckdns': "pip, run under QEMU's default (ARMv7) CPU at build time, installs the `armv7l` wheel of `charset-normalizer`, even though the build stage has `gcc`. Setting `PIP_NO_BINARY=charset-normalizer` for `linux/arm/v6` builds it from source for ARMv6", 'certbot/certbot': "pip, run under QEMU's default (ARMv7) CPU at build time, installs `armv7l` wheels: `charset-normalizer`, and `uv`, whose binary is ARMv7. `PIP_NO_BINARY=charset-normalizer` on arm/v6 fixes the first; `uv` needs an ARMv6 build or leaving it out of the arm/v6 image", 'a1ex4/ownfoil': "pip, run under QEMU's default (ARMv7) CPU at build time, installs `armv7l` wheels for `charset-normalizer` and `markupsafe`. Your Dockerfile already special-cases `linux/arm/v6`; adding `PIP_NO_BINARY=charset-normalizer,markupsafe` there builds them from source for ARMv6", 'qd-today/qd': "pip, run under QEMU's default (ARMv7) CPU at build time, installs `armv7l` wheels for `aiohttp`, `charset-normalizer`, `frozenlist`, `markupsafe`, `multidict`, `propcache`, and `yarl`. In the lite line that builds `linux/arm/v6`, `PIP_NO_BINARY` for these builds them from source for ARMv6", 'P3TERX/Aria2-Pro-Docker': 'the image installs `aria2c` with `aria2-install.sh` from P3TERX/Aria2-Pro-Core, which maps every `arm*` machine to the `armhf` static build. That build is cross-compiled with `arm-linux-gnueabihf` and is ARMv7 (Thumb-2, VFPv3, NEON). An ARMv6 `armhf` build in Aria2-Pro-Core, or dropping `linux/arm/v6`, would fix it', 'lpsm-dev/docker-crypto-miner': "`xmrig` is built in the image under QEMU's default CPU, which reports `armv7l`. xmrig's `cmake/cpu.cmake` then sets `ARM_TARGET=7`, and `cmake/flags.cmake` adds `-march=armv7-a -mfpu=neon`. Passing `-DARM_TARGET=6` for `linux/arm/v6` keeps the compiler's ARMv6 default"}

FIXES['silkeh/alertmanager_matrix (GitHub mirror of gitlab.com/slxh/matrix/alertmanager_matrix)'] = FIXES.pop('GitLab: slxh/matrix/alertmanager_matrix') + " (I'm filing this on the GitHub mirror; I see the project's home is on GitLab, so feel free to move it)"
FIXES.update({"storj/edge": "the release path (`Jenkinsfile.private` runs `make images` and `make push-images`) builds the binaries with `scripts/build_components_linux.sh`, which loops `GOARCH=${ARCH}` over `arm arm64 amd64` with no `GOARM` (line 12). Cross-compiled, Go then defaults to `GOARM=7` (`go help environment`), and the `arm32v6` image gets that binary. `scripts/integration_tests_build_image.sh` already passes `GOARM=6`; doing the same for `arm` in `scripts/build_components_linux.sh` would fix the published images", "storj/gateway-st": "the release path (`Jenkinsfile.private` runs `make images` and `make push-images`) builds the binaries with `scripts/build_linux.sh`, which loops `GOARCH=${ARCH}` over `arm arm64 amd64` with no `GOARM` (line 11). Cross-compiled, Go then defaults to `GOARM=7` (`go help environment`), and the `arm32v6` image gets that binary. `scripts/build-image.sh` already passes `GOARM=6`; doing the same for `arm` in `scripts/build_linux.sh` would fix the published images", "bl4ko/netbox-ssot": "the Dockerfile cross-compiles from `$BUILDPLATFORM` with `GOARCH=$TARGETARCH` and no `GOARM` (the image does not use the goreleaser builds), and Go's cross-compiler then defaults to `GOARM=7` (`go help environment`). Adding `ARG TARGETVARIANT` and `GOARM=${TARGETVARIANT#v}` to the build step gives `GOARM=6` for `linux/arm/v6`"})  # verified 2026-11-18, second look


# Clear layout (request in chat): What's wrong / Why / How to fix.
GO_WHY = ("Your Dockerfile cross-compiles Go from `$BUILDPLATFORM` with `GOARCH=${TARGETARCH}` but no `GOARM`. "
          "When Go cross-compiles for `arm` without `GOARM`, it defaults to `GOARM=7` (ARMv7; see `go help environment`), "
          "so the `linux/arm/v6` image gets an ARMv7 binary.")
GO_FIX = ["Pass `GOARM` from the target variant in the build stage:", "", "```dockerfile", "ARG TARGETVARIANT",
          "RUN GOARM=${TARGETVARIANT#v} GOOS=${TARGETOS} GOARCH=${TARGETARCH} go build ...", "```", "",
          "For `linux/arm/v6`, `TARGETVARIANT` is `v6`, so this gives `GOARM=6`; `linux/arm/v7` gets `GOARM=7`. "
          "Go reads `GOARM` only when `GOARCH=arm`, so the other platforms are unaffected."]
def pip_fix(pkgs, extra=""):
    return ["Have pip build these packages from source on arm/v6 only:", "", "```dockerfile", "ARG TARGETVARIANT",
            f'RUN if [ "$TARGETVARIANT" = "v6" ]; then export PIP_NO_BINARY="{pkgs}"; fi; \\', "    pip install ...",
            "```", "", "Building from source needs a compiler in that stage (for example `apk add gcc musl-dev`)." + extra]
PIP_WHY = ("pip runs under QEMU during the arm/v6 build. QEMU's default CPU reports `armv7l`, so pip installs the "
           "`armv7l` wheels, whose compiled modules need ARMv7.")
DROP = "Or, if no one needs ARMv6, drop `linux/arm/v6` from the platform list."
HOWTO = {
 "olareg/olareg": (GO_WHY, GO_FIX), "regclient/regclient": (GO_WHY, GO_FIX), "kjanat/chatlogger-api-go": (GO_WHY, GO_FIX),
 "sentriz/gonic": (GO_WHY, GO_FIX), "AlexxIT/go2rtc": (GO_WHY, GO_FIX), "digitalis-io/vals-operator": (GO_WHY, GO_FIX),
 "bl4ko/netbox-ssot": (GO_WHY + " (The image is built by the Dockerfile, not from the goreleaser builds.)", GO_FIX),
 "vgist/dockerfiles": (GO_WHY.replace("Your Dockerfile", "`frp/Dockerfile`"), GO_FIX),
 "silkeh/alertmanager_matrix (GitHub mirror of gitlab.com/slxh/matrix/alertmanager_matrix)": (
     GO_WHY + " (I'm filing this on the GitHub mirror; I see the project's home is on GitLab, so feel free to move it.)", GO_FIX),
 "theohbrothers/docker-terraform": ("For `linux/arm/v6` the image downloads the upstream `linux_arm` release binary "
     "(the `armhf` mapping in `generate/functions/Generate-DownloadBinary.ps1`). That binary is built with `GOARM=7`, so it "
     "cannot run on ARMv6, and nothing in this repository can change that.",
     ["Drop `linux/arm/v6` from the platform lists (`generate/definitions/VARIANTS.ps1`), unless upstream starts "
      "publishing an ARMv6 build."]),
 "theohbrothers/docker-kubectl": ("For `linux/arm/v6` the image downloads the upstream `linux_arm` release binary "
     "(the `armhf` mapping in `generate/functions/Generate-DownloadBinary.ps1`). That binary is built with `GOARM=7`, so it "
     "cannot run on ARMv6, and nothing in this repository can change that.",
     ["Drop `linux/arm/v6` from the platform lists (`generate/definitions/VARIANTS.ps1`), unless upstream starts "
      "publishing an ARMv6 build."]),
 "0xJacky/nginx-ui": ("Your own `nginx-ui` binaries are fine: the workflow builds `GOARM` 7, 6, and 5 and copies the "
     "matching one. The broken files are s6-overlay's (`execline` and the rest): the Dockerfile maps `arm/v6` to "
     "`S6_ARCH=\"arm\"`, which is s6-overlay's ARMv7 build.",
     ["Use s6-overlay's ARMv6 build for `arm/v6`. Its README lists `armhf` for `arm/v6` (\"Raspberry Pi 1\"):", "",
      "```diff", '-    "arm/v6"*) S6_ARCH="arm" ;; \\', '+    "arm/v6"*) S6_ARCH="armhf" ;; \\', "```"]),
 "storj/edge": ("The release path (`Jenkinsfile.private` runs `make images` and `make push-images`) builds the binaries "
     "with `scripts/build_components_linux.sh`, which loops `GOARCH=${ARCH}` over `arm arm64 amd64` with no `GOARM` "
     "(line 12). Cross-compiled, Go then defaults to `GOARM=7`, and the `arm32v6` image gets that binary.",
     ["Add `GOARM=6` to that `go build` line, as `scripts/integration_tests_build_image.sh` already does:", "",
      "```sh", "CGO_ENABLED=0 GOOS=linux GOARCH=${ARCH} GOARM=6 go build ...", "```", "",
      "Go reads `GOARM` only for `GOARCH=arm`, so the arm64 and amd64 builds stay the same."]),
 "storj/gateway-st": ("The release path (`Jenkinsfile.private` runs `make images` and `make push-images`) builds the "
     "binaries with `scripts/build_linux.sh`, which loops `GOARCH=${ARCH}` over `arm arm64 amd64` with no `GOARM` "
     "(line 11). Cross-compiled, Go then defaults to `GOARM=7`, and the `arm32v6` image gets that binary.",
     ["Add `GOARM=6` to that `go build` line, as `scripts/build-image.sh` already does:", "",
      "```sh", "CGO_ENABLED=0 GOOS=linux GOARCH=${ARCH} GOARM=6 go build ...", "```", "",
      "Go reads `GOARM` only for `GOARCH=arm`, so the arm64 and amd64 builds stay the same."]),
 "manbearwiz/youtube-dl-server": (PIP_WHY + " Here: `charset-normalizer`, `markupsafe`, and `websockets`.",
     pip_fix("charset-normalizer,markupsafe,websockets", " Your Dockerfile already installs `gcc` and `libc-dev`.")),
 "msroest/sabnzbd_exporter": (PIP_WHY + " Here: `charset-normalizer`.", pip_fix("charset-normalizer")),
 "infinityofspace/certbot_dns_duckdns": (PIP_WHY + " Here: `charset-normalizer` (pip prefers the wheel even though the "
     "build stage has `gcc`).", pip_fix("charset-normalizer", " Your build stage already has `gcc` and `musl-dev`.")),
 "certbot/certbot": (PIP_WHY + " Here: `charset-normalizer`, and `uv`, whose wheel holds an ARMv7 binary.",
     pip_fix("charset-normalizer") + ["", "`uv` has no ARMv6 build in its wheels, so on arm/v6 it needs building from "
                                         "source or leaving out of the image."]),
 "a1ex4/ownfoil": (PIP_WHY + " Here: `charset-normalizer` and `markupsafe`.",
     pip_fix("charset-normalizer,markupsafe", " Your Dockerfile already special-cases `linux/arm/v6`, so it can go there.")),
 "qd-today/qd": (PIP_WHY + " Here: `aiohttp`, `charset-normalizer`, `frozenlist`, `markupsafe`, `multidict`, `propcache`, "
     "and `yarl`.", pip_fix("aiohttp,charset-normalizer,frozenlist,markupsafe,multidict,propcache,yarl",
                            " This belongs in the lite line, which builds `linux/arm/v6`.")),
 "P3TERX/Aria2-Pro-Docker": ("The image installs `aria2c` with `aria2-install.sh` from P3TERX/Aria2-Pro-Core, which maps "
     "every `arm*` machine to the `armhf` static build. That build is cross-compiled with `arm-linux-gnueabihf` and comes "
     "out ARMv7 (Thumb-2, VFPv3, NEON).",
     ["Publish an ARMv6 `armhf` build in Aria2-Pro-Core (compiled for ARMv6, for example `-march=armv6 -mfpu=vfp "
      "-mfloat-abi=hard` with a toolchain that supports it), and have the installer pick it for `armv6l`. Or drop "
      "`linux/arm/v6` from this image's platforms."]),
 "lpsm-dev/docker-crypto-miner": ("`xmrig` is compiled in the image while QEMU's default CPU reports `armv7l`. xmrig's "
     "`cmake/cpu.cmake` then sets `ARM_TARGET=7`, and `cmake/flags.cmake` adds `-march=armv7-a -mfpu=neon`.",
     ["Tell xmrig's CMake the real target on arm/v6:", "", "```sh",
      'if [ "$TARGETVARIANT" = "v6" ]; then ARM="-DARM_TARGET=6"; fi', "cmake .. $ARM ...", "```", "",
      "xmrig adds ARM flags only when `ARM_TARGET` is greater than 6, so the compiler's own ARMv6 default is used. "
      "(The build stage needs `ARG TARGETVARIANT`.)"]),
 "hashicorp/actions-docker-build (one issue for 6 HashiCorp images)": ("The product workflows (for example "
     "`hashicorp/packer` and `hashicorp/envconsul`, `.github/workflows/build.yml`) build the `arm` binary with "
     "`goarch: arm` and no `GOARM`, so it comes out `GOARM=7` (Go's cross-compile default). This action's "
     "`arm_version` input defaults to `\"6\"`, so the image is published as `linux/arm/v6` with an ARMv7 binary inside.",
     ["Either of these would fix it:", "", "- build the `arm` binaries with `GOARM=6` (in `hashicorp/consul`, "
      "`.github/workflows/build-distros.yml` already builds one, but it is not the one in the image), or",
      "- pass `arm_version: \"7\"`, so the image is labeled `linux/arm/v7`. Docker on an ARMv6 board then refuses "
      "it instead of starting something that crashes."]),
}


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
    publish = sys.argv[sys.argv.index("--publish-date") + 1] if "--publish-date" in sys.argv else "[publish date]"
    rows = json.load(open(os.path.join(LAB, "validation", "t11-list.json")))["images"]
    p4 = runs([os.path.join(LAB, "runs", "2026-11-18-t11-P4-1", "runs.jsonl")])
    p2 = runs([os.path.join(LAB, "runs", f"2026-11-17-t11-P2-{i}", "runs.jsonl") for i in (1, 2, 3)])
    enr = {}
    for p in glob.glob(os.path.join(ROOT, "results", "tier1-enriched", "*.json")):
        d = json.load(open(p))
        enr[d["ref"]] = d
    by = collections.defaultdict(list)
    for n, t in TARGETS.items():
        if t:
            by[t].append(n)
    out = ["# Disclosure drafts (sent 2026-11-18; links in `sent.jsonl`)", "",
           "Generated by `lab/outreach/make-drafts.py` from the T11 records and the tier 1 scan. Evidence is inline. "
           "Before any is sent: the fix marked **to verify** is checked against the project's build files, "
           "the publish date is set (30 days after sending), and the study owner says yes in chat. No message for "
           + ", ".join(f"{n} `{r}`" for n, r in SKIPPED.items()) + ": the first three no longer have `linux/arm/v6` at `:latest`; Boundary Community Edition was archived on 2026-10-08 with no further fixes planned (its README).", ""]
    for t, ns in by.items():
        out += [f"## {t}", ""]
        if t.startswith("netalertx"):
            out += ["**Comment on #1694** (thread read 2026-11-18: the capability cause is already found and documented there; the open question is ARMv6):", "", NETALERTX.format(digest=rows[15]["armv6_digest"], board=BOARD), ""]
            continue
        out += ["**Title:** `linux/arm/v6` image crashes on Raspberry Pi Zero W (ARMv6)", "",
                "> Hi! I'm running a study of container images published for `linux/arm/v6` (Raspberry Pi Zero,",
                "> Zero W, Pi 1), testing them on a real Pi Zero W.", ">", "> **What's wrong**", ">"]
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
            out += [f">   - **`{name}`** (arm/v6 manifest `{row['armv6_digest']}`): `{f.get('path')}` is {what}{many}. "
                    f"On a Raspberry Pi Zero W, {res}, in 5 of 5 runs."]
            ent = "" if not cmd else f" --entrypoint {t2['argv'][0]}"
            args = "" if not cmd else " " + " ".join(f'"{a}"' if " " in a else a for a in t2["argv"][1:])
            how.append(f">   - `{name}`: `docker run --rm --init --network none --platform linux/arm/v6{ent} "
                       f"{image}{args}`; {check}.")
        why, fix = HOWTO[t]
        q = lambda lines: [("> " + ln) if ln else ">" for ln in lines]
        out += [">", "> **Why**", ">", f"> {why} Under QEMU's default CPU (ARMv7) the same image runs, which is likely "
                "why CI doesn't catch it.", ">", "> **How to fix**", ">"] + q(fix) + [">", f"> {DROP}", ">",
                "> **How I tested, so you can check it**", ">", f">   - Board: {BOARD}; 5 runs each."]
        out += how
        out += [">   - Without a Pi: on an x86 machine with QEMU binfmt, the same command with "
                "`-e QEMU_CPU=arm1176` (QEMU's ARMv6 model) is killed by SIGILL; without it, it runs.", ">",
                f"> I plan to publish the study on {publish}, and it may name affected images; I'd like to say whether",
                "> this one is fixed by then. No reply is needed. I'm happy to test a new build on the board.", ""]
        assert all(4 in (p2[rows[n - 1]["ref"]].get("T1", set()) | p2[rows[n - 1]["ref"]].get("T2", set()))
                   for n in ns), f"P2 reproducer claim not supported for {t}"
    print("\n".join(out))


if __name__ == "__main__":
    main()
