# qd release `20261206`: board check plan and predictions

Written 2026-12-06, committed before any run of this image. The owner released
tag `20261206`, moved `latest` to it, and asked for the same 5-run Zero W check
on this tag (qd#646 comment 7452764961); the user said to run it.

Image: fix-check entry 14, `qdtoday/qd:20261206`, index
`sha256:f86f4df576cfecb3cd8f857b90973e8baa9638cf2439b7796722f74e682bca3b`,
arm/v6 `sha256:8d69556081a0956c08f16f61381868b7e977af46a758606392eca54ca99118d7`,
pulled by digest. A new build, not the `dev` image checked on 2026-12-03, so
those results do not carry over.

Method, P2 (QEMU arm1176) first, then P4 (Zero W):

1. Fix check (`lab/harness/t11.py --fixcheck --start 14`): T1 runs the image's
   own command for 60 s, T2 the import command in entry 14, 5 runs each.
2. Startup check (`lab/harness/qdstart.py --entry 14`), the same method as
   `qdstart-plan.md`: the image's own command, detached, up to 300 s for
   "Http Server started", one `GET /` from inside the container, 60 s more,
   still running.

Predictions, on both platforms, 5 of 5:

- Fix check: T1 `running`, T2 `exit-0`.
- Startup check: `started-serving`.

Expected but not part of pass or fail: the start line 25 to 40 s in on P2 and
120 to 200 s on P4 (the `dev` image: about 30 s and 145 s; this build adds a
startup re-exec into `.venv` and new dependencies); `GET /` returns 200.

A miss is any CPU fault (SIGILL, SIGSEGV, SIGBUS, SIGTRAP), a T2 exit other than
0, `not-started-in-limit`, or no HTTP response.
