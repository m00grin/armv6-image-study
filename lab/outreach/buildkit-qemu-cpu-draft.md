# DRAFT, not sent: emulating an ARMv6 CPU for linux/arm/v6 builds

Two issues, fifth version (2026-11-19), after protocols 1.18 and 1.19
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
