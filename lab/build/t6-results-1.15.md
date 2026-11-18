# T6 results against the expected outcomes (protocol 1.15)

Generated from `lab/build/B*/build.json` and `lab/runs/2026-11-18-t6-*`. Expected: proposals/build-1.15.md section 5.

| Build | `uname -m` in build | pip installed | `_speedups` SHA-256 | Attributes | T2 P1 | T2 P2 | T2 P3 | T2 P4 |
|---|---|---|---|---|---|---|---|---|
| B1 | `armv7l` | `markupsafe-3.0.4-cp314-cp314-musllinux_1_2_armv7l.whl` | `8c5ca5233f4f19b8...` | v7, Thumb-2, VFPv3-D16 | ok x5 | crash-sigill x5 | ok x5 | crash-other x5 |
| B2 | `armv6l` | `markupsafe-3.0.4.tar.gz` | `cc4c9e05ce359be6...` | v6KZ, Thumb-1, VFPv2 | ok x5 | ok x5 | ok x5 | ok x5 |
| B3 | `armv7l` | `markupsafe-3.0.4.tar.gz` | `f56cbd3fc1d5877c...` | v6KZ, Thumb-1, VFPv2 | ok x5 | ok x5 | ok x5 | ok x5 |
| B4 | `armv6l` | `markupsafe-3.0.4.tar.gz` | `b2ca9afeaa4e5bb3...` | v6KZ, Thumb-1, VFPv2 | ok x5 | ok x5 | ok x5 | ok x5 |

B1's P4 runs: signal 11 (SIGSEGV), exit 139, in all 5. Every cell as expected.
