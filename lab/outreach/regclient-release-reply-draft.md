# Draft (not sent): comment on regclient/regclient#1149 (to sudo-bmitch)

Facts: fix-check entry 15; `lab/runs/2026-12-12-fixcheck-P2-1`,
`2026-12-13-fixcheck-P4-1` (predictions committed first, 4353841); static
scan 2026-12-12 of `regsync:latest` index `sha256:f6d4b781d515` (arm/v6
`sha256:8453025c4da7`, v0.12.0); before: T11 entry 11 (arm/v6
`sha256:35f2d01cbd53`), default command SIGILL 5/5 on the Zero W (`2026-11-18-t11-P4-1`).
Claims checked 2026-12-13 against these records.

---

Thanks for the fix! I tested `regclient/regsync:latest` from v0.12.0 (arm/v6 `sha256:8453025c4da7`) on a Pi Zero W: the default command and `regsync version` both work, 5 of 5 each, where the old image was killed by SIGILL. A static scan agrees: `regsync` is now built with `GOARM=6`.
