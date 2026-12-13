# Sent 2026-12-13 00:25 UTC (by the user, by hand): reply on garethgeorge/backrest#1450 (to garethgeorge)

Facts: fix-check entry 16; `lab/runs/2026-12-12-fixcheck-P2-1`,
`2026-12-13-fixcheck-P4-1` (predictions committed first, 4353841); static
scan 2026-12-12 of `latest` index `sha256:6336dc6ec7d0` (arm/v6
`sha256:10d43c4bfa27`, v1.15.1); before: `t11ext` entry 7 (arm/v6
`sha256:3882937371c8`), `rclone --version` SIGILL 5/5 on the Zero W.
Claims checked 2026-12-13 against these records.

---

Thanks for the fix! I tested `garethgeorge/backrest:v1.15.1` (`latest`, arm/v6 `sha256:10d43c4bfa27`) on a Pi Zero W, 5 runs each:

| Test | v1.14.1 | v1.15.1 |
|---|---|---|
| `rclone --version` | SIGILL | works (Alpine's rclone, "ARMv6 compatible") |
| Default command | runs | runs |

A static scan finds no file built for ARMv7 in the image anymore; every Go binary (backrest, restic, rclone, docker) is built for ARMv6.
