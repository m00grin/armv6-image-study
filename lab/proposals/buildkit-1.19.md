# Proposal for protocol 1.19: the BuildKit change, built and tested

**Status: approved 2026-11-19 as protocol 1.19** (approval in chat: "Approve 1.19"; draft f65e364).

The BuildKit issue draft proposes that BuildKit set `QEMU_CPU=arm1176` for
`linux/arm/v6` steps. 1.18 tested the mechanism by hand. Here the change itself
is built into BuildKit and compared with the same BuildKit without it.

## 1. The change

`lab/emulation/buildkit-qemu-cpu.patch`, on moby/buildkit `master` at
3b8d1adceb5a09fe883480997cf630725b43ec92 (2026-11-19):

- `solver/llbsolver/ops/exec.go`: a helper `addDefaultQEMUCPU(env, platform)`
  that adds `QEMU_CPU=arm1176` when the platform is `linux/arm/v6`, through the
  existing `addDefaultEnvvar` (a value the build set is kept), called in
  `ExecOp.Exec` right after the default `PATH`.
- `solver/llbsolver/ops/exec_test.go`: `TestAddDefaultQEMUCPU`, six cases
  (arm/v6; arm/v6 with `QEMU_CPU=max` already set; arm/v7; arm64; amd64; no
  platform).

## 2. Builders

Two images from that commit with BuildKit's own `Dockerfile` (default target),
`armv6study-buildkit:stock` (clean) and `armv6study-buildkit:patched`. Each runs
as a buildx `docker-container` builder (`docker buildx create --driver
docker-container --driver-opt image=...`), as CI does with
`docker/setup-buildx-action`. Both use the host's QEMU 8.2.2 through binfmt.
Builders and their volumes are removed at the end (`docker buildx rm`).

## 3. Tests and expected results (written before any run)

| | Test | Stock | Patched |
|---|---|---|---|
| U | `gofmt -l` and `go test ./solver/llbsolver/ops/` (vendored, `--network none`, Go from BuildKit's `Dockerfile`) | pass | pass, including the new test |
| R1 | `RUN uname -m` for `linux/arm/v6` | `armv7l` | `armv6l` |
| R2 | the same, `ENV QEMU_CPU=max` first (opting out) | `armv7l` | `armv7l` |
| R3 | `RUN uname -m` for `linux/arm/v7` | `armv7l` | `armv7l` |
| R4 | `RUN echo "QEMU_CPU=${QEMU_CPU:-unset}"` for `linux/amd64` | `unset` | `unset` |
| R5 | the T6 Dockerfile, no build args (as B1), as builds B6 (stock) and B7 (patched) | B1's result: `armv7l`, the `musllinux_1_2_armv7l` wheel, v7, Thumb-2 | B2's result: `armv6l`, sdist built, v6KZ (or v6K), Thumb-1, VFPv2 |
| R6 | B7's image config `Env` | (not run) | no `QEMU_CPU` |
| R7 | B7, T2 on the Zero W (P4), 5 runs, 120 s (`t6.py t2`), image removed after | (not run) | ok 5 of 5 (exit 0, `&lt;a&gt;`) |

R1 to R4: `docker buildx build --builder <b> --no-cache --progress plain`,
`alpine:3.22@sha256:49340b346798875b5592e5d420241f2f9cfba5f47e62ebb1446a1b34734e898f`,
the line read from the build log. No mixed results
expected; each runs once (a build log is deterministic for these; R5 and R7
are the main evidence). B6 is not run on the board: B1, built the same way, is
already recorded there (SIGSEGV 5 of 5).

**What the result would show:** that the change does what the issue says, only
for arm/v6, can be switched off, stays out of the image, and that an arm/v6
image built by the patched BuildKit runs on the real chip where the stock build
crashes.

## 4. Limits

- Host QEMU 8.2.2 (Ubuntu), not the tonistiigi QEMU as binfmt handler; 1.18 E1
  and E2 showed that one honors `QEMU_CPU` the same way.
- No BuildKit integration test suite; only the package's unit tests.
- Downloads: Go modules are vendored; BuildKit's `Dockerfile` pulls its base
  images; R5 fetches from Alpine and PyPI as T6 did.

## 5. Order

Commit this proposal, the patch, and the harness change (builds B6 and B7 in
`t6.py`); get approval; build both images; U; create builders; R1 to R6; R7 on
the board; remove builders; analysis; update the issue draft.
