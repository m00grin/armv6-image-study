# DRAFT, not sent: emulating an ARMv6 CPU for linux/arm/v6 builds

Two issues, third version (2026-11-19), after protocol 1.18
(`lab/emulation/results-1.18.md`). Checked against moby/buildkit `master` at
3b8d1adceb5a (latest release v0.35.0) and tonistiigi/binfmt `master` at
e41434fefad6.

## Background (not sent)

- **What each repo asks for.** BuildKit: the "Feature or enhancement request"
  form (one field, Description); its `issue_reporting_guide.md` asks for a
  search for existing issues, a reproducer that runs in containers, the tool
  versions, and a check on the latest release. binfmt: no template, blank
  issues; there is no CONTRIBUTING file.
- **Earlier issues.** docker/buildx#304 and #329 (2020) were closed with "there
  is only one `qemu-arm`, binfmt can't see the variant". #667 (open) is a user
  setting `QEMU_CPU=arm1176` by hand. None proposes that BuildKit set it.
- **Where the code is.** `getEmulator` picks by architecture only
  (`solver/llbsolver/ops/exec_binfmt.go`); `archutil` lists arm/v6 whenever one
  arm binary runs (`util/archutil/detect.go`, 93 to 103); `exec.go` already
  fills in a default `PATH` with `addDefaultEnvvar`, which keeps a value the
  build set itself. binfmt's `cpu-max-arm` patch makes `max` the default CPU.
- **Reproducer**, run 2026-11-19 on the workstation with the default builder
  (BuildKit v0.35.0, buildx v0.39.0, Docker 29.10.0, host binfmt from Ubuntu
  `qemu-user-static` 1:8.2.2+ds-0ubuntu1.18): `armv7l`, then `armv6l`.
- **binfmt fix check**, 2026-11-19: their Dockerfile at e41434fefad6 with
  `QEMU_VERSION=v11.0.5`, `QEMU_TARGETS=arm-linux-user` (first try with `arm`
  failed at configure: "Unknown target name"; my error). All 9 patches
  applied; probes under the result, 5 runs each: default ctl, addw, cbz, it
  all exit 1; `arm1176` ctl exit 1, addw, cbz, it status 132 (SIGILL).
- **Image names.** None: the report is not public until 2026-12-18. Numbers
  only.

## Issue 1: moby/buildkit

**Title:** Emulate an ARMv6 CPU for `linux/arm/v6` RUN steps

**Description**

> Hi! I've been testing container images published for `linux/arm/v6`
> (Raspberry Pi Zero, Zero W, Pi 1) on a real Pi Zero W. Many of them crash
> with illegal instructions, and one of the main causes is how they are built,
> so I think this is the one place where a single change helps every project.
>
> **What happens**
>
> Under QEMU, a `RUN` step for `linux/arm/v6` runs on an ARMv7 CPU. There is
> one `qemu-arm` for every arm variant, and `tonistiigi/binfmt` builds it with
> the newest CPU as the default (its `cpu-max-arm` patch). So the build sees
> `uname -m` = `armv7l`, and anything that picks binaries by machine type, such
> as pip choosing wheels, puts ARMv7 code into the arm/v6 image. It crashes on
> ARMv6 hardware, and CI doesn't notice, because CI runs it on the same ARMv7
> emulation.
>
> **Reproducer** (BuildKit v0.35.0, buildx v0.39.0, Docker 29.10.0, x86-64
> host with QEMU binfmt):
>
> ```dockerfile
> FROM alpine:3.22
> RUN uname -m
> RUN QEMU_CPU=arm1176 uname -m
> ```
>
> ```console
> $ docker buildx build --no-cache --progress plain --platform linux/arm/v6 .
> #5 [2/3] RUN uname -m
> #5 0.187 armv7l
> #6 [3/3] RUN QEMU_CPU=arm1176 uname -m
> #6 0.217 armv6l
> ```
>
> **What it does to real images**
>
> - One Dockerfile (`python:3.14-alpine`, `pip install markupsafe==3.0.4`)
>   built for `linux/arm/v6`: pip installs the `musllinux_1_2_armv7l` wheel,
>   and the image crashes on the Zero W with SIGSEGV, 5 of 5. The same build
>   with `QEMU_CPU=arm1176`: pip builds from source, and the image runs on the
>   Zero W, 5 of 5. Nothing else differs.
> - Of 1,685 `linux/arm/v6` tags I scanned, 138 crash with SIGILL at startup
>   under QEMU `arm1176` and never under the default CPU. On a random sample,
>   QEMU `arm1176` and the real Zero W agreed on a CPU fault for 53 of 55
>   images (Cohen's kappa 0.926), so `arm1176` is a good stand in for the real
>   chip.
>
> **How it could be fixed**
>
> binfmt can't tell v6 from v7, but BuildKit can: the exec op knows its target
> platform, and QEMU's user mode reads `QEMU_CPU` from the environment, also
> when it is started through binfmt_misc. A sketch for `ExecOp.Exec` in
> `solver/llbsolver/ops/exec.go`, next to the default `PATH` (not tested as a
> patch):
>
> ```go
> // linux/arm/v6 runs on the same qemu-arm as v7, whose default CPU is ARMv7 or
> // newer. Ask for an ARMv6 core, unless the build set QEMU_CPU itself.
> if p := e.platform; p != nil && p.OS == "linux" && p.Architecture == "arm" && p.Variant == "v6" {
>     meta.Env = addDefaultEnvvar(meta.Env, "QEMU_CPU", "arm1176")
> }
> ```
>
> - It goes into the process environment only, not the image config.
> - `addDefaultEnvvar` keeps a value the Dockerfile sets, so `ENV QEMU_CPU=max`
>   (or any other CPU) turns it off for one build.
> - Without QEMU (native ARM hosts) the variable does nothing.
> - Builds that download and run ARMv7 binaries in a `RUN` would now fail
>   under emulation. For an arm/v6 target I think that's the point, but it's
>   your call whether this is the default or opt in.
>
> **What I checked**
>
> - The `qemu-arm` in `tonistiigi/binfmt` (`qemu-v10.2.3`, and `master` with
>   11.0.2) honors `QEMU_CPU=arm1176` despite `cpu-max-arm`: `uname -m` is
>   `armv6l` and a Thumb-2 instruction gives SIGILL, 5 of 5. Without it,
>   `armv7l`.
> - `ENV QEMU_CPU=arm1176` at the top of the pip Dockerfile above, so every
>   `RUN` starts with it, as the sketch would set it: `armv6l`, pip builds from
>   source, the image runs on the Zero W 5 of 5, and the build took 54.0 s
>   against 52.7 s.
> - Not tested: the sketch as a patch, the binfmt QEMU registered as the
>   host's handler (I ran it directly), and `linux/arm/v5`.
>
> **Until then**, a workaround for anyone building arm/v6: set `QEMU_CPU` in
> the arm/v6 build steps, for example `RUN QEMU_CPU=arm1176 pip install ...`.
> On old binfmt releases, QEMU's ARMv6 models still run CBZ and IT, which real
> ARMv6 chips trap; I've asked binfmt for a release with the fix: (link).
>
> Earlier discussion: docker/buildx#304 and docker/buildx#329 (closed, "one
> qemu-arm for all variants"), docker/buildx#667. I'll publish the study on
> 2026-12-18 and am happy to test a patch on the board.

## Issue 2: tonistiigi/binfmt

**Title:** Update QEMU to v11.0.5: CBZ, CBNZ, and IT run on ARMv6 CPU models

**Body**

> Hi! I test `linux/arm/v6` images with `QEMU_CPU=arm1176` and on a real
> Raspberry Pi Zero W (ARM1176). With the current binfmt images, the two
> disagree on some code that real ARMv6 chips can't run.
>
> **What happens**
>
> QEMU before v11.0.5 and v11.1.2 runs the 16-bit Thumb instructions CBZ,
> CBNZ, and IT on its ARMv6 CPU models (`arm1176`, `arm1136`, `arm11mpcore`).
> ARMv6 doesn't have them, and the real chip traps. So code that passes under
> emulation is killed by SIGILL on the Pi. I saw this in two real images,
> where the CBZ is the first instruction of a library constructor.
>
> Fixed upstream by c05e01a88581 ("Make CBZ/CBNZ UNDEF before v6T2") and
> 50d6757147db ("Make IT insn undef when not present"), both marked for
> stable and released in v11.0.5 and v11.1.2. The latest release here,
> `qemu-v10.2.3` (also `latest`, the default of `docker/setup-qemu-action`),
> and `master` (v11.0.2) don't have them.
>
> One-instruction probes (static ARM binaries), `QEMU_CPU=arm1176`, 5 runs
> each:
>
> | `qemu-arm` | CBZ | IT |
> |---|---|---|
> | `tonistiigi/binfmt:qemu-v10.2.3` | runs | runs |
> | `tonistiigi/binfmt:master` (11.0.2) | runs | runs |
> | QEMU v11.1.2, built from the tag | SIGILL | SIGILL |
> | real ARM1176 (Pi Zero W) | SIGILL | SIGILL |
>
> **How to fix**
>
> Bump the default in `docker-bake.hcl`:
>
> ```diff
>  variable "QEMU_VERSION" {
> -  default = "v11.0.2"
> +  default = "v11.0.5"
>  }
> ```
>
> `aports.config` matches on major.minor, so 11.0.5 uses the same Alpine
> patches as 11.0.2. I built your `Dockerfile` (`master` e41434fefad6) with
> only that change (`--build-arg QEMU_VERSION=v11.0.5 --build-arg
> QEMU_TARGETS=arm-linux-user --build-arg QEMU_PRESERVE_ARGV0=1 --target
> binaries`): every patch applied (`cpu-max-arm`, `meson`, `preserve-argv0`,
> and the Alpine ones), and the `qemu-arm` it produced (`v11.0.5`) gives
> SIGILL on CBZ and IT under `QEMU_CPU=arm1176`, 5 of 5, and still runs them
> by default. I didn't build the `buildkit` target, so
> `buildkit-direct-execve-v11.0` on 11.0.5 is untested.
>
> Then a release, so `latest` picks it up. Thanks for maintaining this!

## Before sending

- Re-check both `master` branches, binfmt's releases, and buildx#667 on the
  day.
- Post binfmt first, then put its link into the BuildKit issue.
- Send only after the user approves the exact text.
