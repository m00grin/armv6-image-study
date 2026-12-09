# Draft (not sent): reply on raspberrypi/trixie-feedback#122 (to jumaka)

Facts: comment 7531500675 (2026-12-08 21:15 UTC); upstream commit
129bfbabbeab (2026-11-20 22:21 UTC, "Enable runtime NEON detection in CMake
when -mfpu=neon is needed"), newest libwebp tag v1.6.0 (checked 2026-12-08);
T13 (`lab/webp/results-1.20.md`, `lab/runs/2026-11-21-webpfix-{P3,P4}-1/`):
CMake builds in Raspberry Pi OS Trixie, parent ef1ef5a8d2a9 SIGILL 10/10 on
the Zero W, fix ok 10/10 on the Zero W, NEON still reported and ok 10/10 on
the Zero 2 W. Claims checked 2026-12-08 against these records.

---

Thanks for confirming on your Zero W! That matches the cause: on armhf the configure/make build adds a run-time NEON check, and the CMake build doesn't.

Update for the Raspberry Pi maintainers: libwebp fixed its CMake build upstream in https://github.com/webmproject/libwebp/commit/129bfbabbeabd361b7dc88cafaa73660c05d847a (not in a release yet; v1.6.0 is still the newest). I built it with CMake in Raspberry Pi OS Trixie and tested it, 10 runs each: on the Zero W it decodes both test files (the commit before it: SIGILL, 10 of 10), and on a Zero 2 W it still uses NEON.
