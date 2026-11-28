# Draft reply: manbearwiz/youtube-dl-server#424 (after PR #429)

Not sent. Facts: `lab/runs/2026-11-28-fixcheck-P2-1` and `-P4-1`,
predictions committed first (263b0af); the T11 runs (before); static scans of
2026-11-28 08:07 UTC. Send only after the user approves the exact text.

---

Thanks for the fix, and for the CI check! I tested the rebuilt `latest` on the Pi Zero W (arm/v6 `sha256:9e04b6e1361a`), 5 runs each:

| Test | before (`sha256:d4f1c67f0167`) | after |
|---|---|---|
| Default command | SIGSEGV | starts, `/healthz` returns 200, still running at 60 s |
| `import charset_normalizer.cd, charset_normalizer.md, markupsafe, websockets` | SIGSEGV (`cd` alone) | exit 0 |

A static scan finds none of the four ARMv7 modules anymore. All good on real ARMv6 hardware.

One correction to my report: of the "8 such files", only 4 came from wheels, as your PR says. The other 4 are Alpine's `libdav1d` and `libtheora` libraries, which are still flagged but don't come from your build. libdav1d checks the CPU at run time, and Alpine's build decoded correctly on the Zero W in my tests; libtheora I haven't tested.
