# Corrections to four posted fixes (drafts, not posted)

From `fix-audit-2026-11-24.md`. Each goes as a comment on the original issue.
Checked 2026-11-24: each flagged arm/v6 image is unchanged (same manifest digest
as in the post), and each build file quoted is on the default branch. None of
the corrected fixes was built.

## 1. certbot/certbot discussion #10831

See `certbot-reply-draft.md` (also answers the collaborator's questions).

## 2. qd-today/qd #646

---

A correction to my fix above, sorry: I wrote it for pip, but `Dockerfile.lite` installs with uv (`uv pip sync`), and `a76yyyy/qiandao:latest`'s modules are in `/usr/src/app/.venv`, so that's where they come from. uv reads its own settings, not `PIP_NO_BINARY`. Its equivalent is `UV_NO_BINARY_PACKAGE`, a space-separated list. On arm/v6 only, in that `RUN` before `uv pip sync`:

```sh
if [ "$TARGETVARIANT" = "v6" ]; then export UV_NO_BINARY_PACKAGE="aiohttp charset-normalizer frozenlist markupsafe multidict propcache yarl"; fi && \
```

(with `ARG TARGETVARIANT` in that stage). That step already installs `build-base` and `python3-dev`. The cause is the same as before: under QEMU's default CPU the build reports `armv7l`, so uv picks the `armv7l` wheels. I haven't built this. Dropping `linux/arm/v6` would still work too.

---

## 3. lpsm-dev/docker-crypto-miner #242

---

A correction, sorry: the `-DARM_TARGET=6` fix I suggested won't work. In xmrig v6.22.0 (the version your Dockerfile pins), `ARM_TARGET` 6 or lower leaves `XMRIG_ARM` off (`cmake/cpu.cmake`), so CMake builds the x86 code instead (`CryptoNight_x86.h`, which includes `<x86intrin.h>`, and the x86 `BasicCpuInfo.cpp`). That won't compile for ARM. As far as I can tell, xmrig's build supports ARM only from ARMv7, so the fix here is to drop `linux/arm/v6` from the platform list. The diagnosis above (`/bin/xmrig` is ARMv7, SIGILL on the Zero W) stands.

---

## 4. swarmpit/installer #15

---

A correction to "rebuilding should fix it", sorry: your Dockerfile pins `FROM docker:25.0.5`, and that image's arm/v6 variant has the same problem (`containerd`, `ctr`, `dockerd`, `runc`, `docker-init`, and others are ARMv7 builds; 8 files, my scan today). So a rebuild as it is wouldn't help. `docker:29.10.0` (currently `latest`) scans clean for arm/v6, so moving the base to it should fix the image. That's from the scan only; I haven't built or run it. Or drop `linux/arm/v6`.

---
