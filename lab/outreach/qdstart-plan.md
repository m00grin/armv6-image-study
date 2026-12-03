# qd `dev` startup check: plan and predictions

Written 2026-12-03, committed before any run of this check. Asked for by the
user ("run the tests properly") after the fix check
(`2026-12-03-fixcheck-P4-1`): on the Zero W, T1 stayed up for its 60 s limit
with no crash, but the log had not yet shown "Http Server started", so it did
not show that the server finishes starting. The maintainer asked whether it
"starts cleanly" (qd#646).

Image: fix-check entry 13, `qdtoday/qd:dev`, arm/v6
`sha256:8e61b1e42945b051958b87eea3130cca0951acb0dc9d48c43748537d882b4325`,
pulled by that digest.

Method (`lab/harness/qdstart.py`): 5 runs on P2 (QEMU arm1176), then 5 on P4
(Zero W). Each run: the ready check, then the image's own command with T1's
flags, detached and without `--rm`. Every 5 s it reads the container state and
log, for up to 300 s. Once the log shows "Http Server started", it sends one
HTTP GET to `http://127.0.0.1:80/` from inside the container (the image's own
Python, following redirects), waits 60 s more, and checks that the container
is still running. Then it stops and removes the container.

Outcomes: `started-serving` (start logged, an HTTP response, still running
60 s later), `crash-sigill` or `crash-other` (exit code over 128),
`not-started-in-limit` (running at 300 s without the start line), `other`.

Predictions, on both platforms, 5 of 5: `started-serving`. Expected but not
part of pass or fail: the start line within about 15 s on P2 (it came about
5 s in during the fix check) and between 60 and 300 s on P4; an HTTP status of
200 after redirects. A miss is any CPU fault (SIGILL, SIGSEGV, SIGBUS,
SIGTRAP), `not-started-in-limit`, or no HTTP response.

## Results (added after the runs)

`2026-12-03-qdstart-P2-1` (00:57 to 01:05 UTC) and `2026-12-03-qdstart-P4-1`
(Zero W, 01:05 to 01:48 UTC). **Prediction met on both: `started-serving`
5 of 5**, no CPU fault. Start line at 30.4 to 30.5 s on P2 and 144.6 to 146.1 s
on P4 (from the `docker run -d` call, polled every 5 s); `GET /` returned 200
(15,336 bytes) in every run, logged by the server at about 0.45 s on P2 and
2.2 to 2.4 s on P4; every container was still running 60 s later. The side
expectation of "about 15 s" on P2 was wrong: it came from my misreading of the
fix check's log (the start line there also came 27 to 29 s in). The only
warnings were the image's own (no ddddocr module, no Redis on localhost, the
two `[QD]` configuration notices), the same on both platforms.
