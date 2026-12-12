# Sent 2026-12-09 05:15 UTC (by the user, by hand): reply on raspberrypi/trixie-feedback#122 (to jumaka)

Facts: comment 7531500675 (2026-12-08 21:15 UTC); upstream commit
129bfbabbeab (2026-11-20 22:21 UTC, "Enable runtime NEON detection in CMake
when -mfpu=neon is needed"), newest libwebp tag v1.6.0 (checked 2026-12-08);
T13 (`lab/webp/results-1.20.md`, `lab/runs/2026-11-21-webpfix-{P3,P4}-1/`):
CMake builds in Raspberry Pi OS Trixie, parent ef1ef5a8d2a9 SIGILL 10/10 on
the Zero W, fix ok 10/10 on the Zero W, NEON still reported and ok 10/10 on
the Zero 2 W. Claims checked 2026-12-08 against these records.

---

Thanks for confirming 👍  That fits: on armhf the configure/make build adds a run-time NEON check, CMake doesn't.

For the maintainers: libwebp fixed the CMake build upstream in https://github.com/webmproject/libwebp/commit/129bfbabbeabd361b7dc88cafaa73660c05d847a (not released yet). Built in Trixie, it decodes on the Zero W (10 of 10, the commit before it: SIGILL) and still uses NEON on a Zero 2 W.
