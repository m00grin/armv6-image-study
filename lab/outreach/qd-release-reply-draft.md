# Sent 2026-12-06 08:26 UTC (by the user, by hand): reply on qd-today/qd#646 (to a76yyyy), release `20261206`

Facts: `lab/runs/2026-12-06-fixcheck-P2-1`, `-P4-1`, `2026-12-06-qdstart-P2-1`,
`-P4-1` (plan and predictions committed first, 68386f8, `qd-release-plan.md`);
static scan 2026-12-06 of index `sha256:f86f4df576cf` (arm/v6
`sha256:8d69556081a0`): clean, 90 ELF files in site-packages (67 modules plus
23 bundled libraries), all `v6KZ`. Before: `2026-11-18-t11-P4-1` (20261108,
arm/v6 `sha256:2b320033a865`, SIGSEGV at about 44 s). T2 printed the same
hash and cipher results on the Zero W as on amd64. Claims checked 2026-12-06
against these records.

---

Confirmed on the Pi Zero W with `qdtoday/qd:20261206` (arm/v6 `sha256:8d69556081a0`), 5 runs each:

| Test | 20261108 (`sha256:2b320033a865`) | 20261206 |
|---|---|---|
| Default command | SIGSEGV after about 45 s | "Http Server started" after about 2.5 min, `GET /` returns 200, still running 60 s later |
| Compiled modules | SIGSEGV | all load (14 packages; for pycryptodome, the AES and SHA-256 modules), and a SHA-256 hash with cryptography and AES with pycryptodome give the same results as on amd64 |

My scan agrees with yours: 67 native modules, all `v6KZ`, and no file in the image is built for ARMv7. Thanks for the fix and the release! I'll list qd as fixed in the study.
