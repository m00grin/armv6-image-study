# Opened 2026-11-24 20:54 UTC (by the user): pull request niccokunzmann/open-web-calendar#1279 (issue #1277)

Opened from branch `fix-arm-v6`, head d0626be477c7 (notebook, 2026-11-24). The change is `lab/owc/pr-1.22.patch`: the Dockerfile and
`docker/pip.conf` parts are byte-identical to the tested `fix-1.22.patch`
(protocol 1.22), plus one changelog line under "v1.52 (Unreleased)". Checked
2026-11-24: applies cleanly to `master` 092437dbfa3d (still the tip); a fresh
clone has no other piwheels or `pip.conf` references (translations excluded).

**Title:** Fix the linux/arm/v6 image on ARMv6 (Pi Zero, Pi 1) and stop using piwheels

---

Fixes #1277, as you suggested there.

**What changes**

- On `linux/arm/v6` only, pip builds lxml and charset-normalizer from source (`PIP_NO_BINARY`, set when `TARGETVARIANT` is `v6`). During the build, QEMU reports `armv7l`, so pip installs their `musllinux_1_2_armv7l` wheels, which the ARMv6 CPU can't run. The other platforms keep their wheels.
- Remove piwheels (`docker/pip.conf` and the `COPY` in the `Dockerfile`). On Python 3.14 the only piwheels wheel pip can install is cryptography 48.0.1's `cp313-abi3-linux_armv7l` wheel. It's built for Raspberry Pi OS (glibc), so on Alpine `import cryptography` fails (`Error loading shared library ld-linux-armhf.so.3`) and the app doesn't start. I built current `master` with only the lxml change for arm/v6 and saw this; arm/v7 would get the same wheel (I didn't build that one). So the next image build from `master` would have this problem. Without piwheels, pip builds cryptography from source on arm, as it did for the published `latest` images.
- A changelog line.

**How I tested it**

Built from a fresh clone of `master` (092437dbfa3d) with this change, `docker buildx build --no-cache --load` under QEMU's default CPU, the way CI builds it. I used the local `docker` driver, not CI's `docker-container` builder. Then I ran three checks with no network:
- start `start-service.sh` and fetch `/` with `wget` until it returns a page;
- import charset-normalizer and the seven lxml modules and parse `<a>x</a>`;
- `import open_web_calendar.app`.

| Image | Where | Result |
|---|---|---|
| linux/amd64 | x86, native | all pass (a check of the tests) |
| linux/arm/v6 | QEMU with an ARMv6 CPU (`QEMU_CPU=arm1176`) | all pass, 5 of 5 each |
| linux/arm/v6 | Raspberry Pi Zero W (ARMv6) | all pass, 5 of 5 each; the page is served about 65 s after start |
| linux/arm/v7 | QEMU default CPU | all pass, 5 of 5 each |
| linux/arm/v7 | Raspberry Pi Zero 2 W, 32-bit OS | all pass, 5 of 5 each |

Static checks on the built images:
- The arm/v6 image has no ARMv7 code; only musl's own loader shows any ARMv7 instructions, as in the base image.
- Neither arm image has files that need glibc.
- The arm/v7 image still uses the `musllinux_1_2_armv7l` wheels for lxml and charset-normalizer.

**Not tested:** `linux/arm64` and `linux/386` (piwheels has no wheels for them, so removing it shouldn't change what they install) and the calendar's features beyond loading the page. Building cryptography and lxml from source makes the arm builds slower. Locally arm/v6 took 39 minutes and arm/v7 19 minutes; CI times may differ.
