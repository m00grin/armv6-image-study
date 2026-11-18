# Disclosure drafts (2026-11-18): NOT SENT

Generated from the T11 records and the scan. Each needs, before it is sent: the suggested fix checked against the project's build files (marked **to verify**), a link to the study (the repository is not public yet), and a yes in chat. Images 15, 64, and 66 get no issue: their `:latest` no longer has `linux/arm/v6`.

## olareg/olareg

**Title:** `linux/arm/v6` image crashes on Raspberry Pi Zero W (ARMv6)

> Hi! I'm running a study of container images published for `linux/arm/v6` (Raspberry Pi Zero, Zero W, Pi 1).
>
> **`ghcr.io/olareg/olareg:alpine`** (arm/v6 manifest `sha256:2ceb86e530c48c380a05e647103e5eacefe510b7ef5b62b7a4ccba2e3686f796`): `/usr/local/bin/olareg` is a Go binary built with `GOARM=7` (ARMv7). On a Raspberry Pi Zero W, starting the image is killed by SIGILL (illegal instruction); running `/usr/local/bin/olareg --version` is killed by SIGILL (illegal instruction), in 5 of 5 runs.
>
> Under QEMU's default CPU the same image runs, because that CPU is ARMv7, which is likely why CI does not catch this.
>
> A likely fix (**to verify** against your build files): build it with `GOARM=6` for `linux/arm/v6` (for example from `TARGETVARIANT`), or drop `linux/arm/v6`.
>
> I plan to publish the study on <date>, and it may name affected images; I'd like to say whether this one is fixed. No reply is needed. I can test a new build on the board if that helps. Details and records: <link>.

## theohbrothers/docker-terraform

**Title:** `linux/arm/v6` image crashes on Raspberry Pi Zero W (ARMv6)

> Hi! I'm running a study of container images published for `linux/arm/v6` (Raspberry Pi Zero, Zero W, Pi 1).
>
> **`theohbrothers/docker-terraform:1.15.9`** (arm/v6 manifest `sha256:678e48d402085aaccd09674c25bebda7a9e92743dee400f12c2d110fba66eba9`): `/usr/local/bin/terraform` is a Go binary built with `GOARM=7` (ARMv7). On a Raspberry Pi Zero W, starting the image is killed by SIGILL (illegal instruction); running `/usr/local/bin/terraform --version` is killed by SIGILL (illegal instruction), in 5 of 5 runs.
>
> Under QEMU's default CPU the same image runs, because that CPU is ARMv7, which is likely why CI does not catch this.
>
> A likely fix (**to verify** against your build files): build it with `GOARM=6` for `linux/arm/v6` (for example from `TARGETVARIANT`), or drop `linux/arm/v6`.
>
> I plan to publish the study on <date>, and it may name affected images; I'd like to say whether this one is fixed. No reply is needed. I can test a new build on the board if that helps. Details and records: <link>.

## GitLab: slxh/matrix/alertmanager_matrix

**Title:** `linux/arm/v6` image crashes on Raspberry Pi Zero W (ARMv6)

> Hi! I'm running a study of container images published for `linux/arm/v6` (Raspberry Pi Zero, Zero W, Pi 1).
>
> **`silkeh/alertmanager_matrix:0.6.1`** (arm/v6 manifest `sha256:864680b0ab8785bb833f69a8ecdc4f0dfa6ae255e92310cfb17b1220a7c99206`): `/usr/local/bin/alertmanager_matrix` is a Go binary built with `GOARM=7` (ARMv7). On a Raspberry Pi Zero W, starting the image is killed by SIGILL (illegal instruction); running `/usr/local/bin/alertmanager_matrix --version` is killed by SIGILL (illegal instruction), in 5 of 5 runs.
>
> Under QEMU's default CPU the same image runs, because that CPU is ARMv7, which is likely why CI does not catch this.
>
> A likely fix (**to verify** against your build files): build it with `GOARM=6` for `linux/arm/v6` (for example from `TARGETVARIANT`), or drop `linux/arm/v6`.
>
> I plan to publish the study on <date>, and it may name affected images; I'd like to say whether this one is fixed. No reply is needed. I can test a new build on the board if that helps. Details and records: <link>.

## theohbrothers/docker-kubectl

**Title:** `linux/arm/v6` image crashes on Raspberry Pi Zero W (ARMv6)

> Hi! I'm running a study of container images published for `linux/arm/v6` (Raspberry Pi Zero, Zero W, Pi 1).
>
> **`theohbrothers/docker-kubectl:1.28.15`** (arm/v6 manifest `sha256:60e96ca2636ab2cb51a510ee98d8c764f371dff3b978c1ef9cf0c70b3faa08bd`): `/usr/local/bin/kubectl` is a Go binary built with `GOARM=7` (ARMv7). On a Raspberry Pi Zero W, starting the image is killed by SIGILL (illegal instruction); running `/usr/local/bin/kubectl --version` is killed by SIGILL (illegal instruction), in 5 of 5 runs.
>
> Under QEMU's default CPU the same image runs, because that CPU is ARMv7, which is likely why CI does not catch this.
>
> A likely fix (**to verify** against your build files): build it with `GOARM=6` for `linux/arm/v6` (for example from `TARGETVARIANT`), or drop `linux/arm/v6`.
>
> I plan to publish the study on <date>, and it may name affected images; I'd like to say whether this one is fixed. No reply is needed. I can test a new build on the board if that helps. Details and records: <link>.

## kjanat/chatlogger-api-go

**Title:** `linux/arm/v6` image crashes on Raspberry Pi Zero W (ARMv6)

> Hi! I'm running a study of container images published for `linux/arm/v6` (Raspberry Pi Zero, Zero W, Pi 1).
>
> **`kjanat/chatlogger-api-worker:latest`** (arm/v6 manifest `sha256:fc55921f381daa8f06ac797740e50ed9eeab2183d7daef4647ca1b1d76e3518e`): `/usr/local/bin/chatlogger-worker` is a Go binary built with `GOARM=7` (ARMv7). On a Raspberry Pi Zero W, starting the image is killed by SIGILL (illegal instruction); running `/usr/local/bin/chatlogger-worker --version` is killed by SIGILL (illegal instruction), in 5 of 5 runs.
>
> Under QEMU's default CPU the same image runs, because that CPU is ARMv7, which is likely why CI does not catch this.
>
> A likely fix (**to verify** against your build files): build it with `GOARM=6` for `linux/arm/v6` (for example from `TARGETVARIANT`), or drop `linux/arm/v6`.
>
> I plan to publish the study on <date>, and it may name affected images; I'd like to say whether this one is fixed. No reply is needed. I can test a new build on the board if that helps. Details and records: <link>.

## 0xJacky/nginx-ui

**Title:** `linux/arm/v6` image crashes on Raspberry Pi Zero W (ARMv6)

> Hi! I'm running a study of container images published for `linux/arm/v6` (Raspberry Pi Zero, Zero W, Pi 1).
>
> **`uozi/nginx-ui:latest`** (arm/v6 manifest `sha256:5cc7ee9f6c6e29deddffc290e0d12c3f1ce3035b5715b65fc818aa9571c2351b`): `/package/admin/execline-2.9.7.0/command/execline` is compiled for ARMv7 (Tag_CPU_arch=v7, Thumb-2), one of 130 such files. On a Raspberry Pi Zero W, starting the image is killed by SIGILL (illegal instruction), in 5 of 5 runs.
>
> Under QEMU's default CPU the same image runs, because that CPU is ARMv7, which is likely why CI does not catch this.
>
> A likely fix (**to verify** against your build files): compile it for ARMv6 on the arm/v6 build, or drop `linux/arm/v6`.
>
> I plan to publish the study on <date>, and it may name affected images; I'd like to say whether this one is fixed. No reply is needed. I can test a new build on the board if that helps. Details and records: <link>.

## sentriz/gonic

**Title:** `linux/arm/v6` image crashes on Raspberry Pi Zero W (ARMv6)

> Hi! I'm running a study of container images published for `linux/arm/v6` (Raspberry Pi Zero, Zero W, Pi 1).
>
> **`ghcr.io/sentriz/gonic:latest`** (arm/v6 manifest `sha256:b36a65ebbd11951cf7a03bb4d632a3e0c512b2553d13fe85fa40196ffcb6e969`): `/usr/local/bin/gonic` is a Go binary built with `GOARM=7` (ARMv7), one of 5 such files. On a Raspberry Pi Zero W, starting the image is killed by SIGILL (illegal instruction); running `/usr/local/bin/gonic --version` is killed by SIGILL (illegal instruction), in 5 of 5 runs.
>
> Under QEMU's default CPU the same image runs, because that CPU is ARMv7, which is likely why CI does not catch this.
>
> A likely fix (**to verify** against your build files): build it with `GOARM=6` for `linux/arm/v6` (for example from `TARGETVARIANT`), or drop `linux/arm/v6`.
>
> I plan to publish the study on <date>, and it may name affected images; I'd like to say whether this one is fixed. No reply is needed. I can test a new build on the board if that helps. Details and records: <link>.

## manbearwiz/youtube-dl-server

**Title:** `linux/arm/v6` image crashes on Raspberry Pi Zero W (ARMv6)

> Hi! I'm running a study of container images published for `linux/arm/v6` (Raspberry Pi Zero, Zero W, Pi 1).
>
> **`kmb32123/youtube-dl-server:latest`** (arm/v6 manifest `sha256:d4f1c67f0167ac4a5ff237e1affda002f3b8c8893f33bf8a6553a984259b9ab6`): `/usr/local/lib/python3.15/site-packages/charset_normalizer/cd.cpython-315-arm-linux-musleabihf.so` is a compiled Python module from a wheel tagged `cp315-cp315-musllinux_1_2_armv7l` (ARMv7), one of 8 such files. On a Raspberry Pi Zero W, starting the image is killed by SIGSEGV (segmentation fault); running `/usr/local/bin/python3 -c import charset_normalizer.cd` is killed by SIGSEGV (segmentation fault), in 5 of 5 runs.
>
> Under QEMU's default CPU the same image runs, because that CPU is ARMv7, which is likely why CI does not catch this.
>
> A likely fix (**to verify** against your build files): install the affected packages from source on arm/v6 (for example `PIP_NO_BINARY=<package>` when `TARGETVARIANT=v6`), or drop `linux/arm/v6`.
>
> I plan to publish the study on <date>, and it may name affected images; I'd like to say whether this one is fixed. No reply is needed. I can test a new build on the board if that helps. Details and records: <link>.

## AlexxIT/go2rtc

**Title:** `linux/arm/v6` image crashes on Raspberry Pi Zero W (ARMv6)

> Hi! I'm running a study of container images published for `linux/arm/v6` (Raspberry Pi Zero, Zero W, Pi 1).
>
> **`alexxit/go2rtc:latest`** (arm/v6 manifest `sha256:1ff5be05aa9099b5d481815e71745228aec107c9843ffe91a693ec4deff04d88`): `/usr/local/bin/go2rtc` is a Go binary built with `GOARM=7` (ARMv7), one of 5 such files. On a Raspberry Pi Zero W, starting the image is killed by SIGILL (illegal instruction); running `/usr/local/bin/go2rtc --version` is killed by SIGILL (illegal instruction), in 5 of 5 runs.
>
> Under QEMU's default CPU the same image runs, because that CPU is ARMv7, which is likely why CI does not catch this.
>
> A likely fix (**to verify** against your build files): build it with `GOARM=6` for `linux/arm/v6` (for example from `TARGETVARIANT`), or drop `linux/arm/v6`.
>
> I plan to publish the study on <date>, and it may name affected images; I'd like to say whether this one is fixed. No reply is needed. I can test a new build on the board if that helps. Details and records: <link>.

## storj/edge

**Title:** `linux/arm/v6` image crashes on Raspberry Pi Zero W (ARMv6)

> Hi! I'm running a study of container images published for `linux/arm/v6` (Raspberry Pi Zero, Zero W, Pi 1).
>
> **`storjlabs/linksharing:latest`** (arm/v6 manifest `sha256:d40d582a0e3658c33addbd085aafc176f3fcf32eac2692928caee5559e17f227`): `/app/linksharing` is a Go binary built with `GOARM=7` (ARMv7). On a Raspberry Pi Zero W, starting the image is killed by SIGILL (illegal instruction), in 5 of 5 runs.
>
> Under QEMU's default CPU the same image runs, because that CPU is ARMv7, which is likely why CI does not catch this.
>
> A likely fix (**to verify** against your build files): build it with `GOARM=6` for `linux/arm/v6` (for example from `TARGETVARIANT`), or drop `linux/arm/v6`.
>
> I plan to publish the study on <date>, and it may name affected images; I'd like to say whether this one is fixed. No reply is needed. I can test a new build on the board if that helps. Details and records: <link>.

## regclient/regclient

**Title:** `linux/arm/v6` image crashes on Raspberry Pi Zero W (ARMv6)

> Hi! I'm running a study of container images published for `linux/arm/v6` (Raspberry Pi Zero, Zero W, Pi 1).
>
> **`regclient/regsync:latest`** (arm/v6 manifest `sha256:35f2d01cbd536e918fc0a29999a914636733fcad3fc30d82006969a4250dffca`): `/regsync` is a Go binary built with `GOARM=7` (ARMv7). On a Raspberry Pi Zero W, starting the image is killed by SIGILL (illegal instruction), in 5 of 5 runs.
>
> Under QEMU's default CPU the same image runs, because that CPU is ARMv7, which is likely why CI does not catch this.
>
> A likely fix (**to verify** against your build files): build it with `GOARM=6` for `linux/arm/v6` (for example from `TARGETVARIANT`), or drop `linux/arm/v6`.
>
> I plan to publish the study on <date>, and it may name affected images; I'd like to say whether this one is fixed. No reply is needed. I can test a new build on the board if that helps. Details and records: <link>.

## storj/gateway-st

**Title:** `linux/arm/v6` image crashes on Raspberry Pi Zero W (ARMv6)

> Hi! I'm running a study of container images published for `linux/arm/v6` (Raspberry Pi Zero, Zero W, Pi 1).
>
> **`storjlabs/gateway:latest`** (arm/v6 manifest `sha256:9b24569bf31567e16b4d43932071e5130551ca7f1b1c2a4d7ab82e830f211311`): `/app/gateway` is a Go binary built with `GOARM=7` (ARMv7). On a Raspberry Pi Zero W, starting the image is killed by SIGILL (illegal instruction), in 5 of 5 runs.
>
> Under QEMU's default CPU the same image runs, because that CPU is ARMv7, which is likely why CI does not catch this.
>
> A likely fix (**to verify** against your build files): build it with `GOARM=6` for `linux/arm/v6` (for example from `TARGETVARIANT`), or drop `linux/arm/v6`.
>
> I plan to publish the study on <date>, and it may name affected images; I'd like to say whether this one is fixed. No reply is needed. I can test a new build on the board if that helps. Details and records: <link>.

## digitalis-io/vals-operator

**Title:** `linux/arm/v6` image crashes on Raspberry Pi Zero W (ARMv6)

> Hi! I'm running a study of container images published for `linux/arm/v6` (Raspberry Pi Zero, Zero W, Pi 1).
>
> **`ghcr.io/digitalis-io/vals-operator:latest`** (arm/v6 manifest `sha256:a78f91d6f49aa4de1edfa56bf98ba0236d966f9813b96e8d64503072d0b74a29`): `/vals-operator` is a Go binary built with `GOARM=7` (ARMv7). On a Raspberry Pi Zero W, starting the image is killed by SIGILL (illegal instruction), in 5 of 5 runs.
>
> Under QEMU's default CPU the same image runs, because that CPU is ARMv7, which is likely why CI does not catch this.
>
> A likely fix (**to verify** against your build files): build it with `GOARM=6` for `linux/arm/v6` (for example from `TARGETVARIANT`), or drop `linux/arm/v6`.
>
> I plan to publish the study on <date>, and it may name affected images; I'd like to say whether this one is fixed. No reply is needed. I can test a new build on the board if that helps. Details and records: <link>.

## bl4ko/netbox-ssot

**Title:** `linux/arm/v6` image crashes on Raspberry Pi Zero W (ARMv6)

> Hi! I'm running a study of container images published for `linux/arm/v6` (Raspberry Pi Zero, Zero W, Pi 1).
>
> **`ghcr.io/bl4ko/netbox-ssot:latest`** (arm/v6 manifest `sha256:e0041b61ac81d071db8470ed3f0e891fa0c3905e11894b18a63a4974760e748b`): `/app/main` is a Go binary built with `GOARM=7` (ARMv7). On a Raspberry Pi Zero W, starting the image is killed by SIGILL (illegal instruction), in 5 of 5 runs.
>
> Under QEMU's default CPU the same image runs, because that CPU is ARMv7, which is likely why CI does not catch this.
>
> A likely fix (**to verify** against your build files): build it with `GOARM=6` for `linux/arm/v6` (for example from `TARGETVARIANT`), or drop `linux/arm/v6`.
>
> I plan to publish the study on <date>, and it may name affected images; I'd like to say whether this one is fixed. No reply is needed. I can test a new build on the board if that helps. Details and records: <link>.

## netalertx/NetAlertX (comment on open issue #1694)

**Comment on #1694** ("python3 fails with "Operation not permitted" (exit 126)"):

> I can reproduce this on a Raspberry Pi Zero W (ARMv6) with
> `ghcr.io/jokob-sk/netalertx-dev:26.10.28` (arm/v6 manifest
> `sha256:fcd3db3e0e5dd84822fb5199f5e4df399c450d6d5f2ab7cc2672621bb0953cce`),
> 5 of 5 runs, under Docker's default settings. The cause I found:
> `/usr/bin/python3.14` in the image carries file capabilities
> (`cap_net_admin,cap_net_raw` with the effective bit set). Docker's default
> capability set has no `NET_ADMIN`, so the kernel refuses to exec it
> ("Operation not permitted"). Under QEMU on an x86 build machine this does not
> happen, since binfmt (without the `C` flag) never applies the file's
> capabilities.
>
> A second problem is behind it on arm/v6: 32 compiled Python modules in the
> image come from `musllinux_*_armv7l` wheels (for example
> `aiohttp/_http_parser.cpython-314-arm-linux-musleabihf.so`). Those need
> ARMv7. Under QEMU's arm1176 (ARMv6) model, `import aiohttp._http_parser` is
> killed by SIGILL. So on a Pi Zero, fixing the capabilities alone would
> probably lead to "Illegal instruction".
>
> Likely fixes (**to verify** against your build): set the capabilities on
> the tools that need them rather than on the Python interpreter, or document
> `cap_add: [NET_ADMIN, NET_RAW]`; and install the compiled packages from
> source on arm/v6 (`PIP_NO_BINARY` when `TARGETVARIANT=v6`), or drop
> `linux/arm/v6`. The same holds for `ghcr.io/jokob-sk/netalertx:latest`
> (32 such modules, checked today).
>
> Details: <link>.

## msroest/sabnzbd_exporter

**Title:** `linux/arm/v6` image crashes on Raspberry Pi Zero W (ARMv6)

> Hi! I'm running a study of container images published for `linux/arm/v6` (Raspberry Pi Zero, Zero W, Pi 1).
>
> **`msroest/sabnzbd_exporter:latest`** (arm/v6 manifest `sha256:e5bef0cecf1a7c1c12bd3e83e00659bf31cf1fb51dc702383838e2b87a847b51`): `/usr/local/lib/python3.13/site-packages/charset_normalizer/md.cpython-313-arm-linux-musleabihf.so` is a compiled Python module from a wheel tagged `cp313-cp313-musllinux_1_2_armv7l` (ARMv7), one of 2 such files. On a Raspberry Pi Zero W, starting the image is killed by SIGSEGV (segmentation fault); running `/usr/local/bin/python3 -c import charset_normalizer.md` is killed by SIGSEGV (segmentation fault), in 5 of 5 runs.
>
> Under QEMU's default CPU the same image runs, because that CPU is ARMv7, which is likely why CI does not catch this.
>
> A likely fix (**to verify** against your build files): install the affected packages from source on arm/v6 (for example `PIP_NO_BINARY=<package>` when `TARGETVARIANT=v6`), or drop `linux/arm/v6`.
>
> I plan to publish the study on <date>, and it may name affected images; I'd like to say whether this one is fixed. No reply is needed. I can test a new build on the board if that helps. Details and records: <link>.

## infinityofspace/certbot_dns_duckdns

**Title:** `linux/arm/v6` image crashes on Raspberry Pi Zero W (ARMv6)

> Hi! I'm running a study of container images published for `linux/arm/v6` (Raspberry Pi Zero, Zero W, Pi 1).
>
> **`ghcr.io/infinityofspace/certbot_dns_duckdns:latest`** (arm/v6 manifest `sha256:be29b5a630249799c70d4c419d66663eb1945326028db5d6b81ac0f0331265b6`): `/opt/venv/lib/python3.14/site-packages/charset_normalizer/cd.cpython-314-arm-linux-musleabihf.so` is a compiled Python module from a wheel tagged `cp314-cp314-musllinux_1_2_armv7l` (ARMv7), one of 2 such files. On a Raspberry Pi Zero W, starting the image is killed by SIGSEGV (segmentation fault); running `/opt/venv/bin/python3 -c import charset_normalizer.cd` is killed by SIGSEGV (segmentation fault), in 5 of 5 runs.
>
> Under QEMU's default CPU the same image runs, because that CPU is ARMv7, which is likely why CI does not catch this.
>
> A likely fix (**to verify** against your build files): install the affected packages from source on arm/v6 (for example `PIP_NO_BINARY=<package>` when `TARGETVARIANT=v6`), or drop `linux/arm/v6`.
>
> I plan to publish the study on <date>, and it may name affected images; I'd like to say whether this one is fixed. No reply is needed. I can test a new build on the board if that helps. Details and records: <link>.

## certbot/certbot

**Title:** `linux/arm/v6` image crashes on Raspberry Pi Zero W (ARMv6)

> Hi! I'm running a study of container images published for `linux/arm/v6` (Raspberry Pi Zero, Zero W, Pi 1).
>
> **`certbot/dns-digitalocean:latest`** (arm/v6 manifest `sha256:8d94a17c872890c00677bdc86f0815bd54c71d3be1c0c4b15c82fa4e01815fb6`): `/usr/local/lib/python3.14/site-packages/charset_normalizer/cd.cpython-314-arm-linux-musleabihf.so` is a compiled Python module from a wheel tagged `cp314-cp314-musllinux_1_2_armv7l` (ARMv7), one of 4 such files. On a Raspberry Pi Zero W, starting the image is killed by SIGSEGV (segmentation fault); running `/usr/local/bin/python3 -c import charset_normalizer.cd` is killed by SIGSEGV (segmentation fault), in 5 of 5 runs.
>
> Under QEMU's default CPU the same image runs, because that CPU is ARMv7, which is likely why CI does not catch this.
>
> A likely fix (**to verify** against your build files): install the affected packages from source on arm/v6 (for example `PIP_NO_BINARY=<package>` when `TARGETVARIANT=v6`), or drop `linux/arm/v6`.
>
> I plan to publish the study on <date>, and it may name affected images; I'd like to say whether this one is fixed. No reply is needed. I can test a new build on the board if that helps. Details and records: <link>.

## a1ex4/ownfoil

**Title:** `linux/arm/v6` image crashes on Raspberry Pi Zero W (ARMv6)

> Hi! I'm running a study of container images published for `linux/arm/v6` (Raspberry Pi Zero, Zero W, Pi 1).
>
> **`a1ex4/ownfoil:latest`** (arm/v6 manifest `sha256:83cfde9da5e7a4f316013b185b04d45602768f393f8925018ad586767b207c37`): `/usr/local/lib/python3.14/site-packages/charset_normalizer/cd.cpython-314-arm-linux-musleabihf.so` is a compiled Python module from a wheel tagged `cp314-cp314-musllinux_1_2_armv7l` (ARMv7), one of 3 such files. On a Raspberry Pi Zero W, starting the image is killed by SIGSEGV (segmentation fault); running `/usr/local/bin/python3 -c import charset_normalizer.cd` is killed by SIGSEGV (segmentation fault), in 5 of 5 runs.
>
> Under QEMU's default CPU the same image runs, because that CPU is ARMv7, which is likely why CI does not catch this.
>
> A likely fix (**to verify** against your build files): install the affected packages from source on arm/v6 (for example `PIP_NO_BINARY=<package>` when `TARGETVARIANT=v6`), or drop `linux/arm/v6`.
>
> I plan to publish the study on <date>, and it may name affected images; I'd like to say whether this one is fixed. No reply is needed. I can test a new build on the board if that helps. Details and records: <link>.

## qd-today/qd

**Title:** `linux/arm/v6` image crashes on Raspberry Pi Zero W (ARMv6)

> Hi! I'm running a study of container images published for `linux/arm/v6` (Raspberry Pi Zero, Zero W, Pi 1).
>
> **`a76yyyy/qiandao:latest`** (arm/v6 manifest `sha256:2b320033a865611576c351d5cc4adb9062cb32ede74fb285407df24e5f460207`): `/usr/src/app/.venv/lib/python3.14/site-packages/aiohttp/_http_parser.cpython-314-arm-linux-musleabihf.so` is a compiled Python module from a wheel tagged `cp314-cp314-musllinux_1_2_armv7l` (ARMv7), one of 13 such files. On a Raspberry Pi Zero W, starting the image is killed by SIGSEGV (segmentation fault); running `/usr/src/app/.venv/bin/python3 -c import aiohttp._http_parser` is killed by SIGSEGV (segmentation fault), in 5 of 5 runs.
>
> Under QEMU's default CPU the same image runs, because that CPU is ARMv7, which is likely why CI does not catch this.
>
> A likely fix (**to verify** against your build files): install the affected packages from source on arm/v6 (for example `PIP_NO_BINARY=<package>` when `TARGETVARIANT=v6`), or drop `linux/arm/v6`.
>
> I plan to publish the study on <date>, and it may name affected images; I'd like to say whether this one is fixed. No reply is needed. I can test a new build on the board if that helps. Details and records: <link>.

## hashicorp/vault-csi-provider

**Title:** `linux/arm/v6` image crashes on Raspberry Pi Zero W (ARMv6)

> Hi! I'm running a study of container images published for `linux/arm/v6` (Raspberry Pi Zero, Zero W, Pi 1).
>
> **`hashicorp/vault-csi-provider:latest`** (arm/v6 manifest `sha256:60c7e48dee7a0b558e91ebc30818b60fff4b44bde4dc99a185265776ca89ebb6`): `/bin/vault-csi-provider` is a Go binary built with `GOARM=7` (ARMv7). On a Raspberry Pi Zero W, starting the image is killed by SIGILL (illegal instruction); running `/bin/vault-csi-provider --version` is killed by SIGILL (illegal instruction), in 5 of 5 runs.
>
> Under QEMU's default CPU the same image runs, because that CPU is ARMv7, which is likely why CI does not catch this.
>
> A likely fix (**to verify** against your build files): build it with `GOARM=6` for `linux/arm/v6` (for example from `TARGETVARIANT`), or drop `linux/arm/v6`.
>
> I plan to publish the study on <date>, and it may name affected images; I'd like to say whether this one is fixed. No reply is needed. I can test a new build on the board if that helps. Details and records: <link>.

## hashicorp/envconsul

**Title:** `linux/arm/v6` image crashes on Raspberry Pi Zero W (ARMv6)

> Hi! I'm running a study of container images published for `linux/arm/v6` (Raspberry Pi Zero, Zero W, Pi 1).
>
> **`hashicorp/envconsul:latest`** (arm/v6 manifest `sha256:c5c6a66ff32cb4c73db40eee6900000eb1f400d8ca388860b2e6f981b9d0e128`): `/bin/envconsul` is a Go binary built with `GOARM=7` (ARMv7). On a Raspberry Pi Zero W, starting the image is killed by SIGILL (illegal instruction); running `/bin/envconsul --version` is killed by SIGILL (illegal instruction), in 5 of 5 runs.
>
> Under QEMU's default CPU the same image runs, because that CPU is ARMv7, which is likely why CI does not catch this.
>
> A likely fix (**to verify** against your build files): build it with `GOARM=6` for `linux/arm/v6` (for example from `TARGETVARIANT`), or drop `linux/arm/v6`.
>
> I plan to publish the study on <date>, and it may name affected images; I'd like to say whether this one is fixed. No reply is needed. I can test a new build on the board if that helps. Details and records: <link>.

## hashicorp/boundary (archived: channel to find)

**Title:** `linux/arm/v6` image crashes on Raspberry Pi Zero W (ARMv6)

> Hi! I'm running a study of container images published for `linux/arm/v6` (Raspberry Pi Zero, Zero W, Pi 1).
>
> **`hashicorppreview/boundary:latest`** (arm/v6 manifest `sha256:b83566900f565896048c9c727dcf124f031aed08d2c90edc95e8eab9a70f6ce2`): `/bin/boundary` is a Go binary built with `GOARM=7` (ARMv7), one of 2 such files. On a Raspberry Pi Zero W, starting the image is killed by SIGILL (illegal instruction); running `/bin/boundary --version` is killed by SIGILL (illegal instruction), in 5 of 5 runs.
>
> **`hashicorp/boundary:latest`** (arm/v6 manifest `sha256:8f6eb871036645a89f3bcb8f7d1286a43b88fcf96b245080307dd81ba98b1867`): `/bin/boundary` is a Go binary built with `GOARM=7` (ARMv7), one of 2 such files. On a Raspberry Pi Zero W, starting the image is killed by SIGILL (illegal instruction); running `/bin/boundary --version` is killed by SIGILL (illegal instruction), in 5 of 5 runs.
>
> Under QEMU's default CPU the same image runs, because that CPU is ARMv7, which is likely why CI does not catch this.
>
> A likely fix (**to verify** against your build files): build it with `GOARM=6` for `linux/arm/v6` (for example from `TARGETVARIANT`), or drop `linux/arm/v6`.
>
> I plan to publish the study on <date>, and it may name affected images; I'd like to say whether this one is fixed. No reply is needed. I can test a new build on the board if that helps. Details and records: <link>.

## vgist/dockerfiles

**Title:** `linux/arm/v6` image crashes on Raspberry Pi Zero W (ARMv6)

> Hi! I'm running a study of container images published for `linux/arm/v6` (Raspberry Pi Zero, Zero W, Pi 1).
>
> **`gists/frp:latest`** (arm/v6 manifest `sha256:a417d6d8ee22e30e99de9594c2b394cdbf10155f0c031977a94036d5db13bfdb`): `/usr/bin/frpc` is a Go binary built with `GOARM=7` (ARMv7), one of 2 such files. On a Raspberry Pi Zero W, starting the image is killed by SIGILL (illegal instruction); running `/usr/bin/frpc --version` is killed by SIGILL (illegal instruction), in 5 of 5 runs.
>
> Under QEMU's default CPU the same image runs, because that CPU is ARMv7, which is likely why CI does not catch this.
>
> A likely fix (**to verify** against your build files): build it with `GOARM=6` for `linux/arm/v6` (for example from `TARGETVARIANT`), or drop `linux/arm/v6`.
>
> I plan to publish the study on <date>, and it may name affected images; I'd like to say whether this one is fixed. No reply is needed. I can test a new build on the board if that helps. Details and records: <link>.

## hashicorp/terraform-mcp-server

**Title:** `linux/arm/v6` image crashes on Raspberry Pi Zero W (ARMv6)

> Hi! I'm running a study of container images published for `linux/arm/v6` (Raspberry Pi Zero, Zero W, Pi 1).
>
> **`hashicorp/terraform-mcp-server:latest`** (arm/v6 manifest `sha256:121c79e65ade2c9699fe1be7ccdb322f37cbc9bbc88f9a945e3533d0074a047d`): `/bin/terraform-mcp-server` is a Go binary built with `GOARM=7` (ARMv7). On a Raspberry Pi Zero W, starting the image is killed by SIGILL (illegal instruction); running `/bin/terraform-mcp-server --version` is killed by SIGILL (illegal instruction), in 5 of 5 runs.
>
> Under QEMU's default CPU the same image runs, because that CPU is ARMv7, which is likely why CI does not catch this.
>
> A likely fix (**to verify** against your build files): build it with `GOARM=6` for `linux/arm/v6` (for example from `TARGETVARIANT`), or drop `linux/arm/v6`.
>
> I plan to publish the study on <date>, and it may name affected images; I'd like to say whether this one is fixed. No reply is needed. I can test a new build on the board if that helps. Details and records: <link>.

## hashicorp/consul-ecs

**Title:** `linux/arm/v6` image crashes on Raspberry Pi Zero W (ARMv6)

> Hi! I'm running a study of container images published for `linux/arm/v6` (Raspberry Pi Zero, Zero W, Pi 1).
>
> **`hashicorp/consul-ecs:latest`** (arm/v6 manifest `sha256:fe69101a5a9f04f6f06fc6c8d4b5064ff1c047d8567544768fad7b37ecd1d78c`): `/bin/consul-ecs` is a Go binary built with `GOARM=7` (ARMv7), one of 2 such files. On a Raspberry Pi Zero W, starting the image is killed by SIGILL (illegal instruction); running `/bin/consul-ecs --version` is killed by SIGILL (illegal instruction), in 5 of 5 runs.
>
> Under QEMU's default CPU the same image runs, because that CPU is ARMv7, which is likely why CI does not catch this.
>
> A likely fix (**to verify** against your build files): build it with `GOARM=6` for `linux/arm/v6` (for example from `TARGETVARIANT`), or drop `linux/arm/v6`.
>
> I plan to publish the study on <date>, and it may name affected images; I'd like to say whether this one is fixed. No reply is needed. I can test a new build on the board if that helps. Details and records: <link>.

## hashicorp/packer

**Title:** `linux/arm/v6` image crashes on Raspberry Pi Zero W (ARMv6)

> Hi! I'm running a study of container images published for `linux/arm/v6` (Raspberry Pi Zero, Zero W, Pi 1).
>
> **`hashicorp/packer:latest`** (arm/v6 manifest `sha256:f0e7f5154fb3249ff9eb35f9761f408cb91bcc8fd8fc42c32bc0127f1ccdb073`): `/bin/packer` is a Go binary built with `GOARM=7` (ARMv7), one of 2 such files. On a Raspberry Pi Zero W, starting the image is killed by SIGILL (illegal instruction); running `/bin/packer --version` is killed by SIGILL (illegal instruction), in 5 of 5 runs.
>
> Under QEMU's default CPU the same image runs, because that CPU is ARMv7, which is likely why CI does not catch this.
>
> A likely fix (**to verify** against your build files): build it with `GOARM=6` for `linux/arm/v6` (for example from `TARGETVARIANT`), or drop `linux/arm/v6`.
>
> I plan to publish the study on <date>, and it may name affected images; I'd like to say whether this one is fixed. No reply is needed. I can test a new build on the board if that helps. Details and records: <link>.

## hashicorp/consul

**Title:** `linux/arm/v6` image crashes on Raspberry Pi Zero W (ARMv6)

> Hi! I'm running a study of container images published for `linux/arm/v6` (Raspberry Pi Zero, Zero W, Pi 1).
>
> **`hashicorp/consul-enterprise:latest`** (arm/v6 manifest `sha256:3101b84ed691e4564221503d46d4b7fe4eda0f83746d4ca650fed95f239896a6`): `/bin/consul` is a Go binary built with `GOARM=7` (ARMv7), one of 2 such files. On a Raspberry Pi Zero W, starting the image is killed by SIGILL (illegal instruction); running `/bin/consul --version` is killed by SIGILL (illegal instruction), in 5 of 5 runs.
>
> Under QEMU's default CPU the same image runs, because that CPU is ARMv7, which is likely why CI does not catch this.
>
> A likely fix (**to verify** against your build files): build it with `GOARM=6` for `linux/arm/v6` (for example from `TARGETVARIANT`), or drop `linux/arm/v6`.
>
> I plan to publish the study on <date>, and it may name affected images; I'd like to say whether this one is fixed. No reply is needed. I can test a new build on the board if that helps. Details and records: <link>.

## P3TERX/Aria2-Pro-Docker

**Title:** `linux/arm/v6` image crashes on Raspberry Pi Zero W (ARMv6)

> Hi! I'm running a study of container images published for `linux/arm/v6` (Raspberry Pi Zero, Zero W, Pi 1).
>
> **`ghcr.io/p3terx/aria2-pro:latest`** (arm/v6 manifest `sha256:77f494a9fa6b40df3377133bac1e88d4bd57e877ec1a0582f6cc6b9058ab7d4c`): `/usr/local/bin/aria2c` is compiled for ARMv7 (Tag_CPU_arch=v7, Thumb-2, Tag_FP_arch=VFPv3, NEON=NEONv1). On a Raspberry Pi Zero W, the image itself starts (its default command does not load that file), but running `/usr/local/bin/aria2c --version` is killed by SIGSEGV (segmentation fault), in 5 of 5 runs.
>
> Under QEMU's default CPU the same image runs, because that CPU is ARMv7, which is likely why CI does not catch this.
>
> A likely fix (**to verify** against your build files): compile it for ARMv6 on the arm/v6 build, or drop `linux/arm/v6`.
>
> I plan to publish the study on <date>, and it may name affected images; I'd like to say whether this one is fixed. No reply is needed. I can test a new build on the board if that helps. Details and records: <link>.

## lpsm-dev/docker-crypto-miner

**Title:** `linux/arm/v6` image crashes on Raspberry Pi Zero W (ARMv6)

> Hi! I'm running a study of container images published for `linux/arm/v6` (Raspberry Pi Zero, Zero W, Pi 1).
>
> **`ghcr.io/lpsm-dev/docker-crypto-miner:latest`** (arm/v6 manifest `sha256:770e180fb3878e7b6ad4aa9c821ec1734bde606cf9fb93bdd952a3bb220d8caa`): `/bin/xmrig` is compiled for ARMv7 (Tag_CPU_arch=v7, Thumb-2, Tag_FP_arch=VFPv3, NEON=NEONv1). On a Raspberry Pi Zero W, the default command exits with status 1 before reaching that file, and running `/bin/xmrig --version` is killed by SIGILL (illegal instruction), in 5 of 5 runs.
>
> Under QEMU's default CPU the same image runs, because that CPU is ARMv7, which is likely why CI does not catch this.
>
> A likely fix (**to verify** against your build files): compile it for ARMv6 on the arm/v6 build, or drop `linux/arm/v6`.
>
> I plan to publish the study on <date>, and it may name affected images; I'd like to say whether this one is fixed. No reply is needed. I can test a new build on the board if that helps. Details and records: <link>.

