# certbot/certbot: paste into the Bug Report form (blank issues are off)

Form: https://github.com/certbot/certbot/issues/new?template=bug.yaml

**Title:** [Bug]: linux/arm/v6 Docker image crashes on Raspberry Pi Zero W (ARMv6)

**OS:** Raspberry Pi OS 13 (trixie) on a Raspberry Pi Zero W (ARMv6), Docker 26.1.5

**Installation method:** Docker image `certbot/dns-digitalocean:latest` (`linux/arm/v6`)

**Certbot Version:** the version in that image (arm/v6 manifest digest given below)

**What happened?**

Hi! I'm running a study of container images published for `linux/arm/v6` (Raspberry Pi Zero,
Zero W, Pi 1), testing them on a real Pi Zero W.



  - **`certbot/dns-digitalocean:latest`** (arm/v6 manifest `sha256:8d94a17c872890c00677bdc86f0815bd54c71d3be1c0c4b15c82fa4e01815fb6`): `/usr/local/lib/python3.14/site-packages/charset_normalizer/cd.cpython-314-arm-linux-musleabihf.so` is a compiled Python module from a wheel tagged `cp314-cp314-musllinux_1_2_armv7l` (ARMv7), one of 4 such files. On a Raspberry Pi Zero W, starting the image is killed by SIGSEGV (segmentation fault), and so is `/usr/local/bin/python3 -c import charset_normalizer.cd`, in 5 of 5 runs.

**Expected behavior**

The `linux/arm/v6` image runs on ARMv6 hardware (Raspberry Pi Zero, Zero W, Pi 1).

**Why**

pip runs under QEMU during the arm/v6 build. QEMU's default CPU reports `armv7l`, so pip installs the `armv7l` wheels, whose compiled modules need ARMv7. Here: `charset-normalizer`, and `uv`, whose wheel holds an ARMv7 binary. Under QEMU's default CPU (ARMv7) the same image runs, which is likely why CI doesn't catch it.

**How to fix**

Have pip build these packages from source on arm/v6 only:

```dockerfile
ARG TARGETVARIANT
RUN if [ "$TARGETVARIANT" = "v6" ]; then export PIP_NO_BINARY="charset-normalizer"; fi; \
    pip install ...
```

Building from source needs a compiler in that stage (for example `apk add gcc musl-dev`).

`uv` has no ARMv6 build in its wheels, so on arm/v6 it needs building from source or leaving out of the image.

Or, if no one needs ARMv6, drop `linux/arm/v6` from the platform list.

**How I tested, so you can check it**

  - Board: Raspberry Pi Zero W Rev 1.1 (ARM1176JZF-S, ARMv6), Raspberry Pi OS 13 (trixie), kernel 6.18.60+rpt-rpi-v6, Docker 26.1.5; 5 runs each.
  - `certbot/dns-digitalocean:latest`: `docker run --rm --init --network none --platform linux/arm/v6 certbot/dns-digitalocean@sha256:8d94a17c872890c00677bdc86f0815bd54c71d3be1c0c4b15c82fa4e01815fb6`; `readelf -A` on it shows `Tag_CPU_arch: v7`.
  - Without a Pi: on an x86 machine with QEMU binfmt, the same command with `-e QEMU_CPU=arm1176` (QEMU's ARMv6 model) is killed by SIGILL; without it, it runs.

I plan to publish the study on 2026-12-18, and it may name affected images; I'd like to say whether
this one is fixed by then. No reply is needed. I'm happy to test a new build on the board.

**Relevant log output:** leave empty (the process is killed by a signal before it logs anything).
