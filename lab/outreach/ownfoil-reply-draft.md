# Sent 2026-12-16 01:36 UTC (by the user, by hand): reply on a1ex4/ownfoil#409 (to a1ex4)

Facts: fix-check entry 17; `lab/runs/2026-12-15-fixcheck-P2-1`, `-P4-1`
(predictions committed first, 6e08798); gunicorn "Listening at" times from
the T1 logs of `-P4-1` (55.0 to 56.3 s in runs 2 to 5; run 1 not within
60 s); static scan 2026-12-15 of `develop-arm` index `sha256:66ea14ba5778`;
before: T11 entry 20 (`latest` arm/v6 `sha256:83cfde9da5e7`), T1 and T2
SIGSEGV 5/5 on the Zero W. Claims checked 2026-12-15 against these records.
The user added the second sentence of the opener; the text below is the
posted text (checked against issuecomment-7755975063).

---

Thank you, that means a lot! I stumbled onto this bug / built the research around me also getting into open source software and older hardware support too.
I tested `develop-arm` (arm/v6 `sha256:3f2ac8a2d8c8`) on the Pi Zero W, 5 runs each:

| Test | `latest` (before) | `develop-arm` |
|---|---|---|
| Default command | SIGSEGV | runs; Gunicorn listening about 56 s after start (4 of 5 runs; the first, cold start took longer than my 60 s window, without crashing) |
| Compiled modules | SIGSEGV (`charset_normalizer`) | all import (markupsafe, Pillow, setproctitle, zstandard, pycryptodome); a Pillow JPEG save and load, zstd, and AES give the same results as on amd64 |

A static scan finds no file built for ARMv7 anymore, and charset-normalizer now runs as pure Python. The smoke test under `arm1176` in CI is a great addition. Looking forward to the release!
