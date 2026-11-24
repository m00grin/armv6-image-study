# Results, protocol 1.21 (T14): open-web-calendar fix

Build F (`fix.patch` on 092437dbfa3d, `python:3.14-alpine@sha256:5862d971…`),
records in `F/`; runs `lab/runs/2026-11-24-owcfix-P2-1` and `-P4-1`.

| | Expected | Result | |
|---|---|---|---|
| B | exit 0 | exit 0, 2,266 s; lxml built from source (1,620 s), charset-normalizer as its pure-Python wheel | met |
| A | no `incompatible`; `mixed` only musl's loader; no wheel tagged `armv7l` | 128 ELF files: 127 compatible, 1 mixed (`ld-musl-armhf.so.1`); 6 wheels tagged `linux_armv7l` | met, except the tag criterion |
| T1 P2 | running 5/5 | error 5/5 (gunicorn: worker failed to boot, ImportError below) | missed |
| T1 P4 | running 5/5 | running 5/5, but no worker had finished booting at 60 s (no error lines yet); not evidence the server works | met as written, uninformative |
| T2 P2, P4 | ok 5/5 | ok 5/5 on both (`<a>x</a>`), no CPU fault | met |
| T3 P2, P4 | exit 0 5/5 | error 5/5 on both: `ImportError: Error loading shared library ld-linux-armhf.so.3` (needed by cryptography's `_rust.abi3.so`) | missed |

Why the misses (found after the runs):

- The tag criterion was wrong: pip names wheels it builds from source with the
  build machine's platform, `linux_armv7l` under QEMU's default CPU. Five of
  the six (bcrypt, cffi, lxml, markupsafe, pyyaml) were built in this build
  (build log) and their code is ARMv6 (A).
- The sixth, cryptography 48.0.1, was downloaded as
  `cryptography-48.0.1-cp313-abi3-linux_armv7l.whl` from piwheels (the
  project's `pip.conf` extra index). Section 1 missed it: an `abi3` wheel
  for cp313 is installable on cp314. Its code is ARMv6 (Tag_CPU_arch v6,
  VFPv2), but it is built for Raspberry Pi OS: it needs glibc's `libc.so.6`
  and `ld-linux-armhf.so.3`, which Alpine (musl) does not have, so
  `import cryptography` fails and the app cannot start, on emulation and the
  board alike. This is not a CPU fault and not caused by the change; the
  change does not touch cryptography.
- The published `latest` (Python 3.13) also has a cryptography wheel tagged
  `cp313-abi3-linux_armv7l` (cryptography 45.0.6, from the cached layers); the
  tag does not say whether it came from piwheels or was built in the build,
  and that image was not run for this.
  (Determined later, before protocol 1.22: both published arm images built
  it from source and link it against musl; proposal 1.22, section 1.)

Images removed from the Zero W and the workstation (`F/loaded-*.json`); the
board had 0 other containers after the run.
