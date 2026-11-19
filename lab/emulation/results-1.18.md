# Protocol 1.18 results (2026-11-19)

Against `proposals/emulation-1.18.md` section 5. Every cell 5 of 5, no mixed
outcomes. Runs: `lab/runs/2026-11-19-emulation-E*`, `lab/build/B5/`,
`lab/runs/2026-11-19-t6-b5-P4-1/`.

| QEMU (`--version`) | `QEMU_CPU` | uname | ctl | addw | cbz | it | As expected |
|---|---|---|---|---|---|---|---|
| E1 binfmt release (10.2.3) | none | `armv7l` | exit-1 | exit-1 | exit-1 | exit-1 | yes |
| E1 | arm1176 | `armv6l` | exit-1 | sigill | exit-1 | exit-1 | yes |
| E2 binfmt `master` (11.0.2) | none | `armv7l` | exit-1 | exit-1 | exit-1 | exit-1 | yes |
| E2 | arm1176 | `armv6l` | exit-1 | sigill | exit-1 | exit-1 | yes |
| E3 upstream 11.1.2 | none | `armv7l` | exit-1 | exit-1 | exit-1 | exit-1 | yes |
| E3 | arm1176 | `armv6l` | exit-1 | sigill | **sigill** | **sigill** | yes |

For comparison, the Zero W (P4, 1.13 and 1.14): ctl exit-1, addw exit-0, cbz
and it sigill. So E3 with `arm1176` matches the board on CBZ and IT; E1 and E2
do not.

**B5** (`ENV QEMU_CPU=arm1176`, every `RUN`): `uname -m` `armv6l`; pip built
the sdist; `_speedups` v6KZ, Thumb-1, VFPv2, as B2; 54.0 s against B2's 52.7 s.
`apk.txt` identical to B2's, but **the module's SHA-256 differs**
(`4ac20e33...` against `cc4c9e05...`): **that prediction was wrong.** B2, B3,
and B4 also all differ from each other at the same size (31,956 bytes), and
B5's module contains pip's random build path (`/tmp/pip-install-...`), so
these source builds are not byte for byte reproducible. As pre-registered, T2
then ran on P4: ok 5 of 5 (exit 0, `&lt;a&gt;`). Image removed from the board
after.

Not part of the protocol: E3's first harness call stopped before any run
because its image holds two `qemu-arm` files (build tree and install); the
harness now takes the installed one, and the two empty run folders were
removed.

Later note (2026-11-19): E1 and E2's `qemu-arm` carry binfmt's
`preserve-argv0` patch, so in the `uname-m` case busybox got argv0 `uname`
and ran that applet, while E3 got `busybox uname -m`. Both run `uname -m`, so
the outcomes stand; the probes take no arguments.
