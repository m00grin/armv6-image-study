Hi! I'm running a study of container images published for `linux/arm/v6` (Raspberry Pi Zero,
Zero W, Pi 1), testing them on a real Pi Zero W.

**What's wrong**

  - **`ghcr.io/lpsm-dev/docker-crypto-miner:latest`** (arm/v6 manifest `sha256:770e180fb3878e7b6ad4aa9c821ec1734bde606cf9fb93bdd952a3bb220d8caa`): `/bin/xmrig` is compiled for ARMv7 (Tag_CPU_arch=v7, Thumb-2, Tag_FP_arch=VFPv3, NEON=NEONv1). On a Raspberry Pi Zero W, the image exits before it loads that file, but `/bin/xmrig --version` is killed by SIGILL (illegal instruction), in 5 of 5 runs.

**Why**

`xmrig` is compiled in the image while QEMU's default CPU reports `armv7l`. xmrig's `cmake/cpu.cmake` then sets `ARM_TARGET=7`, and `cmake/flags.cmake` adds `-march=armv7-a -mfpu=neon`. Under QEMU's default CPU (ARMv7) the same image runs, which is likely why CI doesn't catch it.

**How to fix**

Drop `linux/arm/v6` from the platform list. As far as I can tell, xmrig's build supports ARM only from ARMv7: in v6.22.0 (the version your Dockerfile pins), an `ARM_TARGET` of 6 or lower leaves `XMRIG_ARM` off (`cmake/cpu.cmake`), so CMake builds the x86 code instead (`CryptoNight_x86.h`, which includes `<x86intrin.h>`, and the x86 `BasicCpuInfo.cpp`), which won't compile for ARM.

**How I tested, so you can check it**

  - Board: Raspberry Pi Zero W Rev 1.1 (ARM1176JZF-S, ARMv6), Raspberry Pi OS 13 (trixie), kernel 6.18.60+rpt-rpi-v6, Docker 26.1.5; 5 runs each.
  - `ghcr.io/lpsm-dev/docker-crypto-miner:latest`: `docker run --rm --init --network none --platform linux/arm/v6 --entrypoint /bin/xmrig ghcr.io/lpsm-dev/docker-crypto-miner@sha256:770e180fb3878e7b6ad4aa9c821ec1734bde606cf9fb93bdd952a3bb220d8caa --version`; `readelf -A` on it shows `Tag_CPU_arch: v7`.
  - Without a Pi: on an x86 machine with QEMU binfmt, the same command with `-e QEMU_CPU=arm1176` (QEMU's ARMv6 model) is killed by SIGILL; without it, it runs.

I plan to publish the study on 2026-12-18, and it may name affected images; I'd like to say whether
this one is fixed by then. No reply is needed. I'm happy to test a new build on the board.

_Edited 2026-11-24: the fix first suggested `-DARM_TARGET=6`, which would build xmrig's x86 code; it now says to drop `linux/arm/v6`._
