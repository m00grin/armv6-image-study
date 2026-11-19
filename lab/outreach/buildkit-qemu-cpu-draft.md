# Sent 2026-11-19: emulating an ARMv6 CPU for linux/arm/v6 builds

Posted as tonistiigi/binfmt#372 (10:23 UTC) and moby/buildkit#7447 (10:23 UTC,
with `(link)` replaced by `tonistiigi/binfmt#372` and the form heading
`### Description`), on the user's "Post both". Bodies checked against this file.

Two issues, sixth version (2026-11-19), after protocols 1.18 and 1.19
(`lab/emulation/results-1.18.md`, `results-1.19.md`). Checked against moby/buildkit `master` at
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
- **binfmt releases and 32-bit hosts** (read 2026-11-19): releases are a
  manual `release.yml` run with a `qemu_version` input (no release from the
  bake default alone). `docker-bake.hcl` says 11.x dropped 32-bit hosts, and
  `:master` has no 386 or arm images while `:qemu-v10.2.3` does, so a plain
  11.x release would drop those; hence option 2. setup-qemu-action's default
  `image` is `docker.io/tonistiigi/binfmt:latest` (its `action.yml`). Only
  related issues: #125 (binfmt image for armv6 hosts, 2023), #314 (aports for
  11.0, closed). QEMU now also has v11.1.3 and v11.2.0-rc1; 11.0.5 is the
  newest 11.0.
- **Backport check**, 2026-11-19: their Dockerfile with `QEMU_VERSION=v10.2.3`
  and `QEMU_PATCHES=cpu-max-arm,armv6-thumb-undef`, the patch set being QEMU's
  11.1 backports 2a9d29d76a12, 1c6befcc91d6, e9fd4f6b8e5f as fetched from
  GitHub (not committed here: QEMU's code, GPL). All applied (offset -46
  lines); probes, 5 runs each: default all exit 1; `arm1176` ctl exit 1, addw,
  cbz, it status 132. Smoke test on both this and the 11.0.5 build: Alpine
  arm/v6 Python 3.14 imports hashlib, sqlite3, zlib, ssl and runs, `armv7l`
  by default and `armv6l` under `arm1176`. Note: binfmt's `preserve-argv0`
  patch makes the first argument after the program its argv0.
- **Image names.** None: the report is not public until 2026-12-18. Numbers
  only.

## Issue 1: moby/buildkit

**Title:** Emulate an ARMv6 CPU for `linux/arm/v6` RUN steps

**Description**

> Hi! I've been testing `linux/arm/v6` images on a real Raspberry Pi Zero W.
> Many crash with illegal instructions, and a common cause is how they're
> built, which BuildKit could fix for every project at once.
>
> **What happens**
>
> There is one `qemu-arm` for every arm variant, and `tonistiigi/binfmt`
> defaults it to the newest CPU (`cpu-max-arm`). So a `linux/arm/v6` build step
> sees `armv7l`, and anything that picks binaries by machine type (pip
> choosing wheels, for one) puts ARMv7 code into the arm/v6 image. It crashes
> on ARMv6 hardware, and CI doesn't notice, because CI tests it on the same
> emulation.
>
> ```dockerfile
> FROM alpine:3.22
> RUN uname -m
> RUN QEMU_CPU=arm1176 uname -m
> ```
>
> ```console
> $ docker buildx build --no-cache --progress plain --platform linux/arm/v6 .
> #5 0.187 armv7l
> #6 0.217 armv6l
> ```
>
> (BuildKit v0.35.0, buildx v0.39.0, Docker 29.10.0, x86-64 host with QEMU
> binfmt.) Of 1,685 `linux/arm/v6` tags I scanned, 138 crash with SIGILL under
> QEMU `arm1176` and never under the default CPU, and `arm1176` matched the
> real Zero W on 53 of 55 images I ran on both.
>
> **How to fix**
>
> binfmt can't tell v6 from v7, but BuildKit knows the target platform, and
> QEMU reads `QEMU_CPU` from the environment. So in
> `solver/llbsolver/ops/exec.go`:
>
> ```go
> func addDefaultQEMUCPU(env []string, p *pb.Platform) []string {
> 	if p != nil && p.OS == "linux" && p.Architecture == "arm" && p.Variant == "v6" {
> 		return addDefaultEnvvar(env, "QEMU_CPU", "arm1176")
> 	}
> 	return env
> }
> ```
>
> called in `ExecOp.Exec` right after the default `PATH`
> (`meta.Env = addDefaultQEMUCPU(meta.Env, e.platform)`). `addDefaultEnvvar`
> keeps a `QEMU_CPU` the build sets, so that's the opt out, and without QEMU
> the variable does nothing. I have it with a table test and can open a PR.
>
> **What I tested**
>
> Stock and patched BuildKit (`master` 3b8d1adceb5a) as `docker-container`
> builders:
>
> | | Stock | Patched |
> |---|---|---|
> | `go test ./solver/llbsolver/ops/` | ok | ok, new test included |
> | `linux/arm/v6` `uname -m` | `armv7l` | `armv6l` |
> | the same with `ENV QEMU_CPU=max` | `armv7l` | `armv7l` |
> | `linux/arm/v7` and `linux/amd64` | unchanged | unchanged |
> | `pip install markupsafe` on `python:3.14-alpine` | ARMv7 wheel | built from source |
> | that image on the Zero W, 5 runs | SIGSEGV 5 of 5 | runs 5 of 5 |
> | `QEMU_CPU` in the image config | | no |
>
> The `qemu-arm` from `tonistiigi/binfmt` (10.2.3 and `master`) honors
> `QEMU_CPU` the same way; I ran it directly, not as the host's handler.
>
> **Trade offs**
>
> - Builds that run ARMv7 binaries during an arm/v6 build would start failing
>   under emulation. I think that's the point, but default or opt in is your
>   call.
> - Source builds replace wrong wheels, so some builds get slower (56 s against
>   36 s above). Emulating `arm1176` itself costs about the same as the
>   default CPU (52.7 s against 52.5 s, one build each).
>
> Until then, `RUN QEMU_CPU=arm1176 ...` works as a workaround. Current binfmt
> releases still run CBZ and IT on ARMv6 models; I've asked there for a QEMU
> update: (link). Earlier: docker/buildx#304, docker/buildx#329,
> docker/buildx#667. I'm happy to test any
> change on the board.

## Issue 2: tonistiigi/binfmt

**Title:** ARMv6 CPU models run CBZ, CBNZ, and IT (fixed in QEMU 11.0.5)

**Body**

> Hi! I test `linux/arm/v6` images under `QEMU_CPU=arm1176` and on a real
> Raspberry Pi Zero W (ARM1176), and with the current binfmt images the two
> disagree on code that ARMv6 chips can't run.
>
> **What happens**
>
> QEMU's ARMv6 models (`arm1176`, `arm1136`, `arm11mpcore`) run the 16-bit
> Thumb instructions CBZ, CBNZ, and IT, which ARMv6 doesn't have; the real chip
> traps. So code that passes under emulation dies with SIGILL on the Pi. I hit
> this in two real images, at a CBZ at the start of a library constructor.
>
> QEMU fixed it in three commits marked for stable (`master` c05e01a88581 and
> 50d6757147db, plus "Make Thumb T1 hint space UNDEF before v6T2"), released
> in v11.0.5 and v11.1.2. `latest` (`qemu-v10.2.3`, the default of
> `docker/setup-qemu-action`) and `master` (11.0.2) don't have them.
>
> One-instruction probes, `QEMU_CPU=arm1176`, 5 runs each:
>
> | `qemu-arm` | CBZ | IT |
> |---|---|---|
> | `tonistiigi/binfmt:qemu-v10.2.3` | runs | runs |
> | `tonistiigi/binfmt:master` (11.0.2) | runs | runs |
> | your `Dockerfile` with QEMU v11.0.5 | SIGILL | SIGILL |
> | your `Dockerfile` with v10.2.3 plus the 3 commits | SIGILL | SIGILL |
> | real ARM1176 (Pi Zero W) | SIGILL | SIGILL |
>
> **How to fix**
>
> I see 11.x no longer builds for 32-bit hosts, so here are two ways, both
> built from your `master` (e41434fefad6) with `QEMU_TARGETS=arm-linux-user`
> and tested as above:
>
> 1. **Move to 11.0.5.** Set `QEMU_VERSION` to `v11.0.5` in `docker-bake.hcl`
>    (from `v11.0.2`) and release with `qemu_version` `v11.0.5`. Nothing else
>    changes: `aports.config` matches on major.minor, and every patch applied.
> 2. **Stay on 10.2.x for now**, with the three commits as a patch set, for
>    example `patches/armv6-thumb-undef/` from their 11.1 backports
>    (2a9d29d76a12, 1c6befcc91d6, e9fd4f6b8e5f), added to `QEMU_PATCHES`. They
>    applied cleanly to v10.2.3 alongside your patches.
>
> In both builds the default CPU still runs CBZ and IT, so nothing changes
> unless `QEMU_CPU` names an ARMv6 model, and Alpine's arm/v6 Python (with
> hashlib, sqlite3, zlib, and ssl) runs the same under both CPUs. I only built
> the `qemu-arm` binary, not the `buildkit` or `desktop` targets. Happy to open
> a PR for either. Thanks for maintaining this!

## Before sending

- Re-check both `master` branches, binfmt's releases, and buildx#667 on the
  day.
- Post binfmt first, then put its link into the BuildKit issue.
- Send only after the user approves the exact text.
