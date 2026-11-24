Hi! I'm running a study of container images published for `linux/arm/v6` (Raspberry Pi Zero,
Zero W, Pi 1), testing them on a real Pi Zero W.

**What's wrong**

  - **`swarmpit/install:1.9`** (arm/v6 manifest `sha256:ac871392a8298df6fb5782199253e70e6c6d58461e60639ca6e20678c7f1707b`): `/usr/local/bin/containerd` is built for ARMv7, one of 5 such files (`containerd`, `ctr`, `docker-init`, and others). On a Raspberry Pi Zero W, starting the image exits with code 1, as it does under QEMU, but `/usr/local/bin/containerd --version` is killed by SIGSEGV (segmentation fault), in 5 of 5 runs, so it fails once that code is used.

**Why**

The `1.9` tag was pushed on 2020-09-29, so it was built on the `docker` base image of that time, and the Docker binaries it carries (`containerd`, `ctr`, `docker-init`, and others) are ARMv7 builds. The installer script itself runs, so this shows up when those binaries are used. Today's Dockerfile uses `docker:25.0.5`; I haven't checked the `edge` tag.

**How to fix**

Rebuild on a newer `docker` base. A rebuild with today's `FROM docker:25.0.5` wouldn't help: that image's arm/v6 variant has the same ARMv7 files (`containerd`, `ctr`, `dockerd`, `runc`, `docker-init`, and others; 8 files, my scan on 2026-11-24). `docker:29.10.0` (currently `latest`) scans clean for arm/v6, so moving the base to it should fix the image. That's from the scan only; I haven't built or run it. Or, if no one needs ARMv6, drop `linux/arm/v6`.

**How I tested, so you can check it**

  - Board: Raspberry Pi Zero W Rev 1.1 (ARM1176JZF-S, ARMv6), Raspberry Pi OS 13 (trixie), kernel 6.18.60+rpt-rpi-v6, Docker 26.1.5; 5 runs each.
  - `docker run --rm --init --network none --platform linux/arm/v6 swarmpit/install@sha256:ac871392a8298df6fb5782199253e70e6c6d58461e60639ca6e20678c7f1707b`, and the same with `--entrypoint` for `/usr/local/bin/containerd --version`.
  - Without a Pi: on an x86 machine with QEMU binfmt, `/usr/local/bin/containerd --version` run with `-e QEMU_CPU=arm1176` (QEMU's ARMv6 model) is killed by SIGILL.

I plan to publish the study on 2026-12-18, and it may name affected images; I'd like to say whether
this one is fixed by then. No reply is needed. I'm happy to test a new build on the board.

_Edited 2026-11-24: the fix first said a rebuild on the current base would do; the pinned `docker:25.0.5` has the same problem, so it now says to move the base._
