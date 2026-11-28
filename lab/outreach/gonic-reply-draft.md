# Draft reply: sentriz/gonic#758 (after the fix, 565dc073a533)

Not sent. Facts: `lab/runs/2026-11-28-fixcheck-P2-2` and `-P4-2`,
predictions committed first (c08dfe9); the T11 runs (before); static scans of
2026-11-28 19:54 UTC. Only `nightly` was tested, not a release.

---

Thanks! I tested today's `nightly` on the Pi Zero W (arm/v6 `sha256:8a1639dbe4fd`), 5 runs each:

| Test | before (`latest`, `sha256:b36a65ebbd11`) | after (`nightly`) |
|---|---|---|
| Default command | SIGILL | runs, then exits 1 with "checking playlist directory: path does not exist" (expected, no config given) |
| `gonic --version` | SIGILL | `v0.23.0` |

A static scan also finds `gonic` is ARMv6 code now. All good on real ARMv6 hardware; `latest` will have it from the next release.
