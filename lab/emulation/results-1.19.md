# Protocol 1.19 results (2026-11-19)

Against `proposals/buildkit-1.19.md` section 3. **Every prediction met.**
BuildKit 3b8d1ad (stock) and 3b8d1ad.m (with `buildkit-qemu-cpu.patch`), each
as a `docker-container` builder, host QEMU 8.2.2. Records: `lab/emulation/bk/`,
`lab/build/B6/`, `lab/build/B7/`, `lab/runs/2026-11-19-t6-b7-P4-1/`.

| | Test | Stock | Patched |
|---|---|---|---|
| U | `gofmt -l`, `go test ./solver/llbsolver/ops/` (Go 1.27.4, offline) | clean, ok | clean, ok; `TestAddDefaultQEMUCPU` 6 of 6 pass |
| R1 | arm/v6 `uname -m` | `armv7l` | `armv6l` |
| R2 | arm/v6, `ENV QEMU_CPU=max` | `armv7l` | `armv7l` |
| R3 | arm/v7 `uname -m` | `armv7l` | `armv7l` |
| R4 | amd64 `QEMU_CPU` | unset | unset |
| R5 | T6 Dockerfile, no args | B6: `armv7l`, `musllinux_1_2_armv7l` wheel, module `8c5ca523...` (the wheel's, as B1), v7, Thumb-2, VFPv3-D16, 35.7 s | B7: `armv6l`, sdist built, v6KZ, Thumb-1, VFPv2, 56.4 s |
| R6 | B7 image config `Env` | | no `QEMU_CPU` |
| R7 | B7 T2 on P4, 5 runs | | ok 5 of 5 (exit 0, `&lt;a&gt;`); image removed after |

Builders removed after (`docker buildx rm`; no builder or volume left).
