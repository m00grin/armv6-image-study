# Disclosure, second round: the 22 images the extension confirmed (drafts)

Found in the claim audit (2026-11-23, `docs/claim-audit.md` section 8): the
extension (protocol 1.17) ran 2026-11-19 to 20, after the first disclosure
(2026-11-18, T11's 34 images), and confirmed 22 more images broken on the Zero W
that were never reported. `lab/validation/t11ext-analysis.md` names them.
Decided by the user 2026-11-23: disclose now, no redaction; names publish on
2026-12-18 as planned (about 25 days after contact), and the report says so.

Facts per image: `lab/validation/t11ext-analysis.md` (P2 and P4 outcomes),
the scan results (flagged files and causes), each project's build files (read
2026-11-23), and the current arm/v6 digest (checked 2026-11-23). Not sent until
the user approves the exact text; the user posts by hand.

| Image | Board (P4) T1 / T2 | Cause | Channel | Action |
|---|---|---|---|---|
| ncabatoff/process-exporter:latest | SIGILL / SIGILL | Go, no GOARM | GitHub issue | new issue |
| promhippie/prometheus-hcloud-sd:2.36.0 | SIGILL / SIGILL | Go, no GOARM | GitHub issue | new issue |
| promhippie/hcloud-exporter:latest | SIGILL / SIGILL | Go, no GOARM (rebuilt since, not rechecked) | GitHub issue (hcloud_exporter) | new issue |
| ghcr.io/iyear/tdl:latest | SIGILL / SIGILL | Go, no GOARM | GitHub issue | new issue |
| ghcr.io/sentriz/wrtag:latest | SIGILL / SIGILL | Go, no GOARM | GitHub issue | new issue |
| garethgeorge/backrest:latest | runs / SIGILL | `rclone selfupdate` under QEMU's default CPU picks `arm-v7` | GitHub issue | new issue |
| niccokunzmann/open-web-calendar:latest | runs / SIGSEGV | lxml armv7l wheel | GitHub issue | new issue |
| d3fk/python_in_bottle:latest | exit 0 / SIGSEGV | charset-normalizer armv7l wheel (rebuilt since, not rechecked) | GitHub issue (Angatar/python_in_bottle) | new issue |
| faucet/faucet:latest, faucet/gauge:latest | runs / SIGSEGV | charset-normalizer armv7l wheel | GitHub issue (faucetsdn/faucet) | one new issue |
| billimek/prometheus-speedtest-exporter:latest | SIGILL / SIGILL | Dockerfile maps `armhf` to script_exporter's `armv7` binary; no ARMv6 release exists | GitHub issue | new issue |
| swarmpit/install:1.9 | exit 1 / SIGSEGV | 2020 build; its Docker binaries are ARMv7 | GitHub issue (swarmpit/installer) | new issue |
| hashicorppreview/consul-enterprise:latest, hashicorp/nomad-autoscaler:0.4.4 | SIGILL / SIGILL | Go, GOARM=7 | hashicorp/actions-docker-build#129 | comment (nomad-autoscaler's current releases have no 32-bit ARM) |
| certbot/dns-dnsimple:latest, certbot/dns-ovh:latest | SIGSEGV / SIGSEGV | charset-normalizer armv7l wheel | certbot discussion #10831 | comment |
| jokobsk/pi.alert:latest | exit 100 / SIGSEGV | armv7l wheels (NetAlertX's older image) | netalertx/NetAlertX#1694 | comment |
| jaedle/cleanup-docker:latest | runs / SIGSEGV | ARMv7 Docker binaries | none needed | `latest` no longer has arm/v6 (checked 2026-11-23) |
| zoeyvid/cloudflared:latest | SIGILL / SIGILL | Go | none: ZoeyVid/cloudflared is archived | not contacted |
| snowdreamtech/unigo:0.5.0-alpine | exit 0 / SIGILL | Go | none: snowdreamtech/UniGo has issues turned off | not contacted |
| cyrilix/argocd:1.2.3 | SIGSEGV / SIGSEGV | whole Debian base is ARMv7 (842 files) | none: last pushed 2022; its likely source fork has issues turned off | not contacted |
| trollin/docker:18.09.6 | exit 0 / SIGSEGV | ARMv7 Docker binaries | none: last pushed 2019, no public source found | not contacted |

New issues: 11. Comments on existing threads: 3. No public channel: 4. No
longer needed: 1. (22 images; faucet's and certbot's and HashiCorp's are two
images each.)

---

# Drafts: new issues

## ncabatoff/process-exporter

**Title:** `linux/arm/v6` image crashes on Raspberry Pi Zero W (ARMv6)

> Hi! I'm running a study of container images published for `linux/arm/v6` (Raspberry Pi Zero,
> Zero W, Pi 1), testing them on a real Pi Zero W.
>
> **What's wrong**
>
>   - **`ncabatoff/process-exporter:latest`** (arm/v6 manifest `sha256:f66d34eca01968dfcc51bf29c549dd8e32c150fa8d5df2d141de1852a32f50a9`): `/bin/process-exporter` is a Go binary built with `GOARM=7` (ARMv7). On a Raspberry Pi Zero W, starting the image is killed by SIGILL (illegal instruction), and so is `/bin/process-exporter --version`, in 5 of 5 runs.
>
> **Why**
>
> Your Dockerfile builds with `GOARCH=$TARGETARCH` on `$BUILDPLATFORM` and no `GOARM`. Go cross-compiles for `arm` with `GOARM=7` (ARMv7) when `GOARM` is not set (see `go help environment`), so the `linux/arm/v6` image gets an ARMv7 binary. Under QEMU's default CPU (ARMv7) the same image runs, which is likely why CI doesn't catch it.
>
> **How to fix**
>
> Pass `GOARM` from the target variant in the build stage:
>
> ```dockerfile
> ARG TARGETVARIANT
> RUN CGO_ENABLED=0 GOARCH=$TARGETARCH GOARM=${TARGETVARIANT#v} make build
> ```
>
> For `linux/arm/v6`, `TARGETVARIANT` is `v6`, so this gives `GOARM=6`; `linux/arm/v7` gets `GOARM=7`. Go reads `GOARM` only when `GOARCH=arm`, so the other platforms are unaffected.
>
> Or, if no one needs ARMv6, drop `linux/arm/v6` from the platform list.
>
> **How I tested, so you can check it**
>
>   - Board: Raspberry Pi Zero W Rev 1.1 (ARM1176JZF-S, ARMv6), Raspberry Pi OS 13 (trixie), kernel 6.18.60+rpt-rpi-v6, Docker 26.1.5; 5 runs each.
>   - `docker run --rm --init --network none --platform linux/arm/v6 ncabatoff/process-exporter@sha256:f66d34eca01968dfcc51bf29c549dd8e32c150fa8d5df2d141de1852a32f50a9`, and the same with `--entrypoint` for `/bin/process-exporter --version`.
>   - Without a Pi: on an x86 machine with QEMU binfmt, `/bin/process-exporter --version` run with `-e QEMU_CPU=arm1176` (QEMU's ARMv6 model) is killed by SIGILL.
>
> I plan to publish the study on 2026-12-18, and it may name affected images; I'd like to say whether
> this one is fixed by then. No reply is needed. I'm happy to test a new build on the board.

## promhippie/prometheus-hcloud-sd

**Title:** `linux/arm/v6` image crashes on Raspberry Pi Zero W (ARMv6)

> Hi! I'm running a study of container images published for `linux/arm/v6` (Raspberry Pi Zero,
> Zero W, Pi 1), testing them on a real Pi Zero W.
>
> **What's wrong**
>
>   - **`promhippie/prometheus-hcloud-sd:2.36.0`** (arm/v6 manifest `sha256:cc82b51e418e73be65c5929b49f697dd79218bd9656732ccd1ec0fd054bfbbe0`): `/usr/bin/prometheus-hcloud-sd` is a Go binary built with `GOARM=7` (ARMv7). On a Raspberry Pi Zero W, starting the image is killed by SIGILL (illegal instruction), and so is `/usr/bin/prometheus-hcloud-sd --version`, in 5 of 5 runs.
>
> **Why**
>
> Your Dockerfile builds with `task generate build GOOS=${TARGETOS} GOARCH=${TARGETARCH}` on `$BUILDPLATFORM` and no `GOARM`. Go cross-compiles for `arm` with `GOARM=7` (ARMv7) when `GOARM` is not set (see `go help environment`), so the `linux/arm/v6` image gets an ARMv7 binary. Under QEMU's default CPU (ARMv7) the same image runs, which is likely why CI doesn't catch it.
>
> **How to fix**
>
> Pass `GOARM` from the target variant in the build stage:
>
> ```dockerfile
> ARG TARGETVARIANT
> RUN ... task generate build GOOS=${TARGETOS} GOARCH=${TARGETARCH} GOARM=${TARGETVARIANT#v}
> ```
>
> For `linux/arm/v6`, `TARGETVARIANT` is `v6`, so this gives `GOARM=6`; `linux/arm/v7` gets `GOARM=7`. Go reads `GOARM` only when `GOARCH=arm`, so the other platforms are unaffected.
>
> Or, if no one needs ARMv6, drop `linux/arm/v6` from the platform list.
>
> (If `task` doesn't pass `GOARM` through to `go build`, it needs to be added there too.)
>
> **How I tested, so you can check it**
>
>   - Board: Raspberry Pi Zero W Rev 1.1 (ARM1176JZF-S, ARMv6), Raspberry Pi OS 13 (trixie), kernel 6.18.60+rpt-rpi-v6, Docker 26.1.5; 5 runs each.
>   - `docker run --rm --init --network none --platform linux/arm/v6 promhippie/prometheus-hcloud-sd@sha256:cc82b51e418e73be65c5929b49f697dd79218bd9656732ccd1ec0fd054bfbbe0`, and the same with `--entrypoint` for `/usr/bin/prometheus-hcloud-sd --version`.
>   - Without a Pi: on an x86 machine with QEMU binfmt, `/usr/bin/prometheus-hcloud-sd --version` run with `-e QEMU_CPU=arm1176` (QEMU's ARMv6 model) is killed by SIGILL.
>
> I plan to publish the study on 2026-12-18, and it may name affected images; I'd like to say whether
> this one is fixed by then. No reply is needed. I'm happy to test a new build on the board.

## promhippie/hcloud_exporter

**Title:** `linux/arm/v6` image crashes on Raspberry Pi Zero W (ARMv6)

> Hi! I'm running a study of container images published for `linux/arm/v6` (Raspberry Pi Zero,
> Zero W, Pi 1), testing them on a real Pi Zero W.
>
> **What's wrong**
>
>   - **`promhippie/hcloud-exporter:latest`** (arm/v6 manifest `sha256:7dd41af71ae7b69e3e5d9e91b79d42bbbbacdd1c0ef44b459f52b40051f35576`): `/usr/bin/hcloud_exporter` is a Go binary built with `GOARM=7` (ARMv7). On a Raspberry Pi Zero W, starting the image is killed by SIGILL (illegal instruction), and so is `/usr/bin/hcloud_exporter --version`, in 5 of 5 runs. (Tested 2026-11-19 on the digest above; `latest` has been rebuilt since, from the same Dockerfile, and I haven't rechecked it.)
>
> **Why**
>
> Your Dockerfile builds with `task generate build GOOS=${TARGETOS} GOARCH=${TARGETARCH}` on `$BUILDPLATFORM` and no `GOARM`. Go cross-compiles for `arm` with `GOARM=7` (ARMv7) when `GOARM` is not set (see `go help environment`), so the `linux/arm/v6` image gets an ARMv7 binary. Under QEMU's default CPU (ARMv7) the same image runs, which is likely why CI doesn't catch it.
>
> **How to fix**
>
> Pass `GOARM` from the target variant in the build stage:
>
> ```dockerfile
> ARG TARGETVARIANT
> RUN ... task generate build GOOS=${TARGETOS} GOARCH=${TARGETARCH} GOARM=${TARGETVARIANT#v}
> ```
>
> For `linux/arm/v6`, `TARGETVARIANT` is `v6`, so this gives `GOARM=6`; `linux/arm/v7` gets `GOARM=7`. Go reads `GOARM` only when `GOARCH=arm`, so the other platforms are unaffected.
>
> Or, if no one needs ARMv6, drop `linux/arm/v6` from the platform list.
>
> (If `task` doesn't pass `GOARM` through to `go build`, it needs to be added there too.)
>
> **How I tested, so you can check it**
>
>   - Board: Raspberry Pi Zero W Rev 1.1 (ARM1176JZF-S, ARMv6), Raspberry Pi OS 13 (trixie), kernel 6.18.60+rpt-rpi-v6, Docker 26.1.5; 5 runs each.
>   - `docker run --rm --init --network none --platform linux/arm/v6 promhippie/hcloud-exporter@sha256:7dd41af71ae7b69e3e5d9e91b79d42bbbbacdd1c0ef44b459f52b40051f35576`, and the same with `--entrypoint` for `/usr/bin/hcloud_exporter --version`.
>   - Without a Pi: on an x86 machine with QEMU binfmt, `/usr/bin/hcloud_exporter --version` run with `-e QEMU_CPU=arm1176` (QEMU's ARMv6 model) is killed by SIGILL.
>
> I plan to publish the study on 2026-12-18, and it may name affected images; I'd like to say whether
> this one is fixed by then. No reply is needed. I'm happy to test a new build on the board.

## iyear/tdl

**Title:** `linux/arm/v6` image crashes on Raspberry Pi Zero W (ARMv6)

> Hi! I'm running a study of container images published for `linux/arm/v6` (Raspberry Pi Zero,
> Zero W, Pi 1), testing them on a real Pi Zero W.
>
> **What's wrong**
>
>   - **`ghcr.io/iyear/tdl:latest`** (arm/v6 manifest `sha256:b83a2b51962b3e35d595fa11b9a3a9ece902f2758057aad25f5db9780b01fb3b`): `/usr/bin/tdl` is a Go binary built with `GOARM=7` (ARMv7). On a Raspberry Pi Zero W, starting the image is killed by SIGILL (illegal instruction), and so is `/usr/bin/tdl --version`, in 5 of 5 runs.
>
> **Why**
>
> Your Dockerfile follows Docker's cross-compilation guide: `GOOS=$TARGETOS GOARCH=$TARGETARCH go build` on `$BUILDPLATFORM`, with no `GOARM` (the guide's example doesn't set it either). Go cross-compiles for `arm` with `GOARM=7` (ARMv7) when `GOARM` is not set (see `go help environment`), so the `linux/arm/v6` image gets an ARMv7 binary. Under QEMU's default CPU (ARMv7) the same image runs, which is likely why CI doesn't catch it.
>
> **How to fix**
>
> Pass `GOARM` from the target variant in the build stage:
>
> ```dockerfile
> ARG TARGETVARIANT
> RUN GOARM=${TARGETVARIANT#v} GOOS=${TARGETOS} GOARCH=${TARGETARCH} ...
> ```
>
> For `linux/arm/v6`, `TARGETVARIANT` is `v6`, so this gives `GOARM=6`; `linux/arm/v7` gets `GOARM=7`. Go reads `GOARM` only when `GOARCH=arm`, so the other platforms are unaffected.
>
> Or, if no one needs ARMv6, drop `linux/arm/v6` from the platform list.
>
> **How I tested, so you can check it**
>
>   - Board: Raspberry Pi Zero W Rev 1.1 (ARM1176JZF-S, ARMv6), Raspberry Pi OS 13 (trixie), kernel 6.18.60+rpt-rpi-v6, Docker 26.1.5; 5 runs each.
>   - `docker run --rm --init --network none --platform linux/arm/v6 ghcr.io/iyear/tdl@sha256:b83a2b51962b3e35d595fa11b9a3a9ece902f2758057aad25f5db9780b01fb3b`, and the same with `--entrypoint` for `/usr/bin/tdl --version`.
>   - Without a Pi: on an x86 machine with QEMU binfmt, `/usr/bin/tdl --version` run with `-e QEMU_CPU=arm1176` (QEMU's ARMv6 model) is killed by SIGILL.
>
> I plan to publish the study on 2026-12-18, and it may name affected images; I'd like to say whether
> this one is fixed by then. No reply is needed. I'm happy to test a new build on the board.

## sentriz/wrtag

**Title:** `linux/arm/v6` image crashes on Raspberry Pi Zero W (ARMv6)

> Hi! I'm running a study of container images published for `linux/arm/v6` (Raspberry Pi Zero,
> Zero W, Pi 1), testing them on a real Pi Zero W.
>
> **What's wrong**
>
>   - **`ghcr.io/sentriz/wrtag:latest`** (arm/v6 manifest `sha256:2bcea5a863569164b36a9df20aa26b3a62483d0d0f59167fce8fbe08f2a81e7f`): `/usr/local/bin/metadata` is a Go binary built with `GOARM=7` (ARMv7), as are the other binaries built from `./cmd/...`. On a Raspberry Pi Zero W, starting the image is killed by SIGILL (illegal instruction), and so is `/usr/local/bin/metadata --version`, in 5 of 5 runs.
>
> **Why**
>
> The builder stage runs `CGO_ENABLED=0 GOOS=$TARGETOS GOARCH=$TARGETARCH go build` on `$BUILDPLATFORM`, with no `GOARM`. Go cross-compiles for `arm` with `GOARM=7` (ARMv7) when `GOARM` is not set (see `go help environment`), so the `linux/arm/v6` image gets an ARMv7 binary. Under QEMU's default CPU (ARMv7) the same image runs, which is likely why CI doesn't catch it. (Same cause as the gonic report I sent on 2026-11-18.)
>
> **How to fix**
>
> Pass `GOARM` from the target variant in the build stage:
>
> ```dockerfile
> ARG TARGETVARIANT
> RUN GOARM=${TARGETVARIANT#v} GOOS=${TARGETOS} GOARCH=${TARGETARCH} ...
> ```
>
> For `linux/arm/v6`, `TARGETVARIANT` is `v6`, so this gives `GOARM=6`; `linux/arm/v7` gets `GOARM=7`. Go reads `GOARM` only when `GOARCH=arm`, so the other platforms are unaffected.
>
> Or, if no one needs ARMv6, drop `linux/arm/v6` from the platform list.
>
> **How I tested, so you can check it**
>
>   - Board: Raspberry Pi Zero W Rev 1.1 (ARM1176JZF-S, ARMv6), Raspberry Pi OS 13 (trixie), kernel 6.18.60+rpt-rpi-v6, Docker 26.1.5; 5 runs each.
>   - `docker run --rm --init --network none --platform linux/arm/v6 ghcr.io/sentriz/wrtag@sha256:2bcea5a863569164b36a9df20aa26b3a62483d0d0f59167fce8fbe08f2a81e7f`, and the same with `--entrypoint` for `/usr/local/bin/metadata --version`.
>   - Without a Pi: on an x86 machine with QEMU binfmt, `/usr/local/bin/metadata --version` run with `-e QEMU_CPU=arm1176` (QEMU's ARMv6 model) is killed by SIGILL.
>
> I plan to publish the study on 2026-12-18, and it may name affected images; I'd like to say whether
> this one is fixed by then. No reply is needed. I'm happy to test a new build on the board.

## garethgeorge/backrest

**Title:** `linux/arm/v6` image crashes on Raspberry Pi Zero W (ARMv6)

> Hi! I'm running a study of container images published for `linux/arm/v6` (Raspberry Pi Zero,
> Zero W, Pi 1), testing them on a real Pi Zero W.
>
> **What's wrong**
>
>   - **`garethgeorge/backrest:latest`** (arm/v6 manifest `sha256:3882937371c8f3be1922af5b1c68eb8313f2efcbf11e0cd84a2c35dd90364f23`): `/usr/bin/rclone` is a Go binary built with `GOARM=7` (ARMv7), the `arm-v7` rclone release. On a Raspberry Pi Zero W, starting the image runs normally, but `/usr/bin/rclone --version` is killed by SIGILL (illegal instruction), in 5 of 5 runs, so it fails once that code is used.
>
> **Why**
>
> `Dockerfile.alpine` runs `rclone selfupdate --stable` during the build. rclone's selfupdate checks the CPU it is running on and, if it can run ARMv7 code, downloads the `arm-v7` build (`cmd/selfupdate/selfupdate.go`). The arm/v6 build runs under QEMU, whose default CPU is ARMv7, so it replaces Alpine's ARMv6 rclone with the ARMv7 one. backrest itself starts, so this shows up only when rclone is used. (#541 shows backrest has Pi Zero users.)
>
> **How to fix**
>
> Skip the self-update on arm/v6 and keep Alpine's `rclone`, which is built for ARMv6:
>
> ```dockerfile
> ARG TARGETVARIANT
> RUN apk --no-cache add tini ca-certificates curl bash rclone openssh tzdata docker-cli && \
>     if [ "$TARGETVARIANT" != "v6" ]; then rclone selfupdate --stable; fi
> ```
>
> Or build the image with `QEMU_CPU=arm1176` set for the arm/v6 steps, so the self-update sees an ARMv6 CPU. Or, if no one needs ARMv6, drop `linux/arm/v6`.
>
> **How I tested, so you can check it**
>
>   - Board: Raspberry Pi Zero W Rev 1.1 (ARM1176JZF-S, ARMv6), Raspberry Pi OS 13 (trixie), kernel 6.18.60+rpt-rpi-v6, Docker 26.1.5; 5 runs each.
>   - `docker run --rm --init --network none --platform linux/arm/v6 garethgeorge/backrest@sha256:3882937371c8f3be1922af5b1c68eb8313f2efcbf11e0cd84a2c35dd90364f23`, and the same with `--entrypoint` for `/usr/bin/rclone --version`.
>   - Without a Pi: on an x86 machine with QEMU binfmt, `/usr/bin/rclone --version` run with `-e QEMU_CPU=arm1176` (QEMU's ARMv6 model) is killed by SIGILL.
>
> I plan to publish the study on 2026-12-18, and it may name affected images; I'd like to say whether
> this one is fixed by then. No reply is needed. I'm happy to test a new build on the board.

## niccokunzmann/open-web-calendar

**Title:** `linux/arm/v6` image crashes on Raspberry Pi Zero W (ARMv6)

> Hi! I'm running a study of container images published for `linux/arm/v6` (Raspberry Pi Zero,
> Zero W, Pi 1), testing them on a real Pi Zero W.
>
> **What's wrong**
>
>   - **`niccokunzmann/open-web-calendar:latest`** (arm/v6 manifest `sha256:3612a9cfc84c015129e6ee9308b841782f4eb6aaebc9526a7f65e45eb2937d6a`): `lxml/_elementpath.cpython-313-arm-linux-musleabihf.so` is a compiled Python module from a `lxml` wheel tagged `musllinux_1_2_armv7l` (ARMv7), one of 7 such files. On a Raspberry Pi Zero W, starting the image runs normally, but `/usr/local/bin/python3 -c "import lxml._elementpath"` is killed by SIGSEGV (segmentation fault), in 5 of 5 runs, so it fails once that code is used.
>
> **Why**
>
> pip runs under QEMU during the arm/v6 build. QEMU's default CPU reports `armv7l`, so pip installs the `armv7l` wheels, whose compiled modules need ARMv7. The web server starts, so this shows up when lxml is used. Under QEMU's default CPU (ARMv7) the same image runs, which is likely why CI doesn't catch it.
>
> **How to fix**
>
> On arm/v6 only, have pip build lxml from source (your Dockerfile already installs the compilers and `libxml2-dev`/`libxslt-dev` for the build):
>
> ```dockerfile
> ARG TARGETVARIANT
> RUN ... && if [ "$TARGETVARIANT" = "v6" ]; then export PIP_NO_BINARY=lxml; fi \
>  && pip install --upgrade --no-cache-dir -r requirements.txt && ...
> ```
>
> Or, if no one needs ARMv6, drop `linux/arm/v6`.
>
> **How I tested, so you can check it**
>
>   - Board: Raspberry Pi Zero W Rev 1.1 (ARM1176JZF-S, ARMv6), Raspberry Pi OS 13 (trixie), kernel 6.18.60+rpt-rpi-v6, Docker 26.1.5; 5 runs each.
>   - `docker run --rm --init --network none --platform linux/arm/v6 niccokunzmann/open-web-calendar@sha256:3612a9cfc84c015129e6ee9308b841782f4eb6aaebc9526a7f65e45eb2937d6a`, and the same with `--entrypoint` for `/usr/local/bin/python3 -c "import lxml._elementpath"`.
>   - Without a Pi: on an x86 machine with QEMU binfmt, `/usr/local/bin/python3 -c "import lxml._elementpath"` run with `-e QEMU_CPU=arm1176` (QEMU's ARMv6 model) is killed by SIGILL.
>
> I plan to publish the study on 2026-12-18, and it may name affected images; I'd like to say whether
> this one is fixed by then. No reply is needed. I'm happy to test a new build on the board.

## Angatar/python_in_bottle

**Title:** `linux/arm/v6` image crashes on Raspberry Pi Zero W (ARMv6)

> Hi! I'm running a study of container images published for `linux/arm/v6` (Raspberry Pi Zero,
> Zero W, Pi 1), testing them on a real Pi Zero W.
>
> **What's wrong**
>
>   - **`d3fk/python_in_bottle:latest`** (arm/v6 manifest `sha256:c6a4396942dd0229259bb00e839f6acc153241272c5529f8fd02b96714054a06`): `charset_normalizer/cd.cpython-315-arm-linux-musleabihf.so` is a compiled Python module from a wheel tagged `musllinux_1_2_armv7l` (ARMv7), one of 2 such files. On a Raspberry Pi Zero W, starting the image exits normally (exit 0), but `/usr/local/bin/python3 -c "import charset_normalizer.cd"` is killed by SIGSEGV (segmentation fault), in 5 of 5 runs (tested 2026-11-19 on the digest above; `latest` has been rebuilt since and I haven't rechecked it), so it fails once that code is used.
>
> **Why**
>
> `pip install bottle requests` runs under QEMU during the arm/v6 build. QEMU's default CPU reports `armv7l`, so pip installs `charset-normalizer`'s `armv7l` wheel (a dependency of `requests`). Python itself starts, so this shows up when the module is imported. Under QEMU's default CPU (ARMv7) the same image runs, which is likely why CI doesn't catch it.
>
> **How to fix**
>
> On arm/v6 only, have pip build charset-normalizer from source; without a compiler it installs its pure-Python version, which works:
>
> ```dockerfile
> ARG TARGETVARIANT
> RUN apk upgrade --no-cache \
>     && if [ "$TARGETVARIANT" = "v6" ]; then export PIP_NO_BINARY=charset-normalizer; fi \
>     && pip install bottle requests
> ```
>
> Or, if no one needs ARMv6, drop `linux/arm/v6`.
>
> **How I tested, so you can check it**
>
>   - Board: Raspberry Pi Zero W Rev 1.1 (ARM1176JZF-S, ARMv6), Raspberry Pi OS 13 (trixie), kernel 6.18.60+rpt-rpi-v6, Docker 26.1.5; 5 runs each.
>   - `docker run --rm --init --network none --platform linux/arm/v6 d3fk/python_in_bottle@sha256:c6a4396942dd0229259bb00e839f6acc153241272c5529f8fd02b96714054a06`, and the same with `--entrypoint` for `/usr/local/bin/python3 -c "import charset_normalizer.cd"`.
>   - Without a Pi: on an x86 machine with QEMU binfmt, `/usr/local/bin/python3 -c "import charset_normalizer.cd"` run with `-e QEMU_CPU=arm1176` (QEMU's ARMv6 model) is killed by SIGILL.
>
> I plan to publish the study on 2026-12-18, and it may name affected images; I'd like to say whether
> this one is fixed by then. No reply is needed. I'm happy to test a new build on the board.

## faucetsdn/faucet

**Title:** `linux/arm/v6` image crashes on Raspberry Pi Zero W (ARMv6)

> Hi! I'm running a study of container images published for `linux/arm/v6` (Raspberry Pi Zero,
> Zero W, Pi 1), testing them on a real Pi Zero W.
>
> **What's wrong**
>
>   - **`faucet/faucet:latest`** (arm/v6 manifest `sha256:2c3aff4a91e1c3bff2c81c71036b57ca0e319ca86ed0a3ad67c0bdade1abfd98`): `charset_normalizer/md.cpython-312-arm-linux-musleabihf.so` is a compiled Python module from a wheel tagged `musllinux_1_2_armv7l` (ARMv7), one of 2 such files. On a Raspberry Pi Zero W, starting the image runs normally, but `/usr/local/bin/python3 -c "import charset_normalizer.md"` is killed by SIGSEGV (segmentation fault), in 5 of 5 runs, so it fails once that code is used.
>   - **`faucet/gauge:latest`** (arm/v6 manifest `sha256:dd21af6967561705a514fe543d2e3da264e899349bd7a6fbebd05476ae619c9f`): the same `charset_normalizer` module. On a Raspberry Pi Zero W, starting the image runs normally, but `/usr/local/bin/python3 -c "import charset_normalizer.md"` is killed by SIGSEGV (segmentation fault), in 5 of 5 runs, so it fails once that code is used.
>
> **Why**
>
> `docker/install-faucet.sh` runs pip under QEMU during the arm/v6 build. QEMU's default CPU reports `armv7l`, so pip installs `charset-normalizer`'s `armv7l` wheel. Faucet and Gauge start, so this shows up when the module is imported. Under QEMU's default CPU (ARMv7) the same images run, which is likely why CI doesn't catch it.
>
> **How to fix**
>
> On arm/v6 only, set `PIP_NO_BINARY=charset-normalizer` for the pip step (for example as a build `ARG`/`ENV` when `TARGETVARIANT=v6`); without a compiler, pip then installs charset-normalizer's pure-Python version, which works. Or, if no one needs ARMv6, drop `linux/arm/v6`.
>
> **How I tested, so you can check it**
>
>   - Board: Raspberry Pi Zero W Rev 1.1 (ARM1176JZF-S, ARMv6), Raspberry Pi OS 13 (trixie), kernel 6.18.60+rpt-rpi-v6, Docker 26.1.5; 5 runs each.
>   - `docker run --rm --init --network none --platform linux/arm/v6 faucet/faucet@sha256:2c3aff4a91e1c3bff2c81c71036b57ca0e319ca86ed0a3ad67c0bdade1abfd98`, and the same with `--entrypoint` for `/usr/local/bin/python3 -c "import charset_normalizer.md"`.
>   - `docker run --rm --init --network none --platform linux/arm/v6 faucet/gauge@sha256:dd21af6967561705a514fe543d2e3da264e899349bd7a6fbebd05476ae619c9f`, and the same with `--entrypoint` for `/usr/local/bin/python3 -c "import charset_normalizer.md"`.
>   - Without a Pi: on an x86 machine with QEMU binfmt, `/usr/local/bin/python3 -c "import charset_normalizer.md"` run with `-e QEMU_CPU=arm1176` (QEMU's ARMv6 model) is killed by SIGILL.
>
> I plan to publish the study on 2026-12-18, and it may name affected images; I'd like to say whether
> this one is fixed by then. No reply is needed. I'm happy to test a new build on the board.

## billimek/prometheus-speedtest-exporter

**Title:** `linux/arm/v6` image crashes on Raspberry Pi Zero W (ARMv6)

> Hi! I'm running a study of container images published for `linux/arm/v6` (Raspberry Pi Zero,
> Zero W, Pi 1), testing them on a real Pi Zero W.
>
> **What's wrong**
>
>   - **`billimek/prometheus-speedtest-exporter:latest`** (arm/v6 manifest `sha256:8fcd30be3ddf682bd8bc5bab1ad86a3b0068c15fe8cce0f831f18f8ae0683d34`): `/usr/local/bin/script_exporter` is the `script_exporter-linux-armv7` release binary (ARMv7). On a Raspberry Pi Zero W, starting the image is killed by SIGILL (illegal instruction), and so is `/usr/local/bin/script_exporter --version`, in 5 of 5 runs.
>
> **Why**
>
> On the arm/v6 image, Alpine's `apk --print-arch` is `armhf`, and the Dockerfile maps `armhf) _arch=armv7`, so it downloads script_exporter's ARMv7 build. script_exporter v2.20.1 publishes only `linux-armv7` and `linux-arm64` for ARM, so there is no ARMv6 binary to download.
>
> **How to fix**
>
> script_exporter has no ARMv6 release, so either build it from source with `GOARM=6` in a build stage, or drop `linux/arm/v6` from the platform list so Pi Zero users get a clear "no matching manifest" error instead of a crash.
>
> **How I tested, so you can check it**
>
>   - Board: Raspberry Pi Zero W Rev 1.1 (ARM1176JZF-S, ARMv6), Raspberry Pi OS 13 (trixie), kernel 6.18.60+rpt-rpi-v6, Docker 26.1.5; 5 runs each.
>   - `docker run --rm --init --network none --platform linux/arm/v6 billimek/prometheus-speedtest-exporter@sha256:8fcd30be3ddf682bd8bc5bab1ad86a3b0068c15fe8cce0f831f18f8ae0683d34`, and the same with `--entrypoint` for `/usr/local/bin/script_exporter --version`.
>   - Without a Pi: on an x86 machine with QEMU binfmt, `/usr/local/bin/script_exporter --version` run with `-e QEMU_CPU=arm1176` (QEMU's ARMv6 model) is killed by SIGILL.
>
> I plan to publish the study on 2026-12-18, and it may name affected images; I'd like to say whether
> this one is fixed by then. No reply is needed. I'm happy to test a new build on the board.

## swarmpit/installer

**Title:** `linux/arm/v6` image crashes on Raspberry Pi Zero W (ARMv6)

> Hi! I'm running a study of container images published for `linux/arm/v6` (Raspberry Pi Zero,
> Zero W, Pi 1), testing them on a real Pi Zero W.
>
> **What's wrong**
>
>   - **`swarmpit/install:1.9`** (arm/v6 manifest `sha256:ac871392a8298df6fb5782199253e70e6c6d58461e60639ca6e20678c7f1707b`): `/usr/local/bin/containerd` is built for ARMv7, one of 5 such files (`containerd`, `ctr`, `docker-init`, and others). On a Raspberry Pi Zero W, starting the image exits normally (exit 1), but `/usr/local/bin/containerd --version` is killed by SIGSEGV (segmentation fault), in 5 of 5 runs, so it fails once that code is used.
>
> **Why**
>
> The `1.9` tag was pushed on 2020-09-29, so it was built on the `docker` base image of that time, and the Docker binaries it carries (`containerd`, `ctr`, `docker-init`, and others) are ARMv7 builds. The installer script itself runs, so this shows up when those binaries are used. Today's Dockerfile uses `docker:25.0.5`; I haven't checked the `edge` tag.
>
> **How to fix**
>
> Rebuilding `1.9` (or pointing users at a newer tag) on the current `docker` base should fix it; `docker:latest`'s arm/v6 image scans clean in my study. Or, if no one needs ARMv6, drop `linux/arm/v6`.
>
> **How I tested, so you can check it**
>
>   - Board: Raspberry Pi Zero W Rev 1.1 (ARM1176JZF-S, ARMv6), Raspberry Pi OS 13 (trixie), kernel 6.18.60+rpt-rpi-v6, Docker 26.1.5; 5 runs each.
>   - `docker run --rm --init --network none --platform linux/arm/v6 swarmpit/install@sha256:ac871392a8298df6fb5782199253e70e6c6d58461e60639ca6e20678c7f1707b`, and the same with `--entrypoint` for `/usr/local/bin/containerd --version`.
>   - Without a Pi: on an x86 machine with QEMU binfmt, `/usr/local/bin/containerd --version` run with `-e QEMU_CPU=arm1176` (QEMU's ARMv6 model) is killed by SIGILL.
>
> I plan to publish the study on 2026-12-18, and it may name affected images; I'd like to say whether
> this one is fixed by then. No reply is needed. I'm happy to test a new build on the board.

---

# Drafts: comments on existing threads

## hashicorp/actions-docker-build#129 (comment)

> Two more HashiCorp images with the same cause turned up in a later round of
> board tests, in case it's useful:
>
>   - **`hashicorppreview/consul-enterprise:latest`** (arm/v6 manifest `sha256:c5d6299aea25f4a36dd44b84ffee8df7b92cf41f806e96ac5045b2fb1680f69c`): `/bin/consul` is a Go binary built with `GOARM=7`. On the Pi Zero W, starting the image is killed by SIGILL, and so is `/bin/consul --version`, in 5 of 5 runs.
>   - **`hashicorp/nomad-autoscaler:0.4.4`** (arm/v6 manifest `sha256:23d51fc43d5ed565fd5d8ae18e51ad82c546488d705915dc8100b5e8066d09e9`): same result for `/bin/nomad-autoscaler`. This is an old tag; current releases (`latest`) publish only amd64 and arm64, so nothing to do unless older tags matter.
>
> Same fix as above. No reply needed.

## certbot/certbot discussion #10831 (comment)

> Two more of the DNS plugin images have the same problem, from a later round
> of board tests; they come from the same Dockerfile, so the fix above covers
> them:
>
>   - **`certbot/dns-dnsimple:latest`** (arm/v6 manifest `sha256:b566008127ca9a663b521bc36df8a631f8af253dfeb7109de5deda4ab5886c3b`)
>   - **`certbot/dns-ovh:latest`** (arm/v6 manifest `sha256:163199c397a385226cde5b474e8b85b0f1ea29668492099b811a59bfbf88c963`)
>
> On a Raspberry Pi Zero W, starting either image is killed by SIGSEGV, and so
> is `python3 -c "import charset_normalizer.cd"`, in 5 of 5 runs (the
> `charset_normalizer` modules come from `musllinux_1_2_armv7l` wheels). No
> reply needed.

## netalertx/NetAlertX#1694 (comment)

> A small addition to my comment above: the older `jokobsk/pi.alert:latest`
> image (arm/v6 manifest `sha256:c142bc2489070de718291154bc47884951cc9efc3857d7d27c0be2cb71609e78`)
> has the same problem. Its `aiohttp`, `propcache`, and `yarl` modules come from
> `musllinux_1_2_armv7l` wheels; on a Pi Zero W, `python3 -c "import aiohttp._http_parser"`
> is killed by SIGSEGV in 5 of 5 runs. In case anyone still runs it on a Pi Zero,
> the fix is the same as for NetAlertX. No reply needed.
