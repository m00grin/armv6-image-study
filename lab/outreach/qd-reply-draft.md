# Sent 2026-12-03 07:16 UTC (by the user, by hand): reply on qd-today/qd#646 (to a76yyyy)

Facts: `lab/runs/2026-12-03-fixcheck-P2-1` and `-P4-1` (predictions
committed first, 4c98849), `2026-12-03-qdstart-P2-1` and `-P4-1` (plan and
predictions committed first, be311f5, `qdstart-plan.md`); the T11 runs
(`2026-11-18-t11-P4-1`, before: SIGSEGV at about 44 s, exit 139); static scan
2026-12-03 00:22 UTC of `dev` (index `sha256:ca89094f1f5b`). charset-normalizer
3.5.2 sdist: `setup.py` and `_build_hook/backend.py` build the Cython modules
only with `CHARSET_NORMALIZER_USE_CYTHON=1` (the build hook then adds Cython to the build requirements). Not built. pycurl's `WHEEL` file in `dev`: `Tag: cp314-cp314-musllinux_1_2_armv6l`. Claims checked 2026-12-03 against these records.

---

Thanks for the fix! I tested `qdtoday/qd:dev` on the Pi Zero W (arm/v6 `sha256:8e61b1e42945`), 5 runs each:

| Test | before (`latest`, `sha256:2b320033a865`) | `dev` |
|---|---|---|
| Default command | SIGSEGV after about 45 s | "Http Server started" after about 2.5 min, `GET /` returns 200, still running 60 s later |
| `import aiohttp._http_parser` | SIGSEGV | works, along with the other compiled modules (aiohttp, frozenlist, markupsafe, multidict, propcache, yarl, pycurl) |

A static scan of `dev` finds no ARMv7 code anymore (13 files before), and pycurl comes from your `musllinux_1_2_armv6l` wheel. All good on real ARMv6 hardware.

One small thing: charset-normalizer ends up without compiled modules on arm/v6, since its source build is pure Python unless `CHARSET_NORMALIZER_USE_CYTHON=1` is set. Just in case you want those too; I haven't tried building it that way.
