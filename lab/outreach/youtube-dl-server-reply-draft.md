# Draft reply: manbearwiz/youtube-dl-server#424 (after PR #429)

Not sent. Facts: `lab/runs/2026-11-28-fixcheck-P2-1` and `-P4-1`,
predictions committed first (263b0af); the T11 runs (before); static scans of
2026-11-28 08:07 UTC. Send only after the user approves the exact text.

---

Thanks for the fix, and for the CI check! I tested the rebuilt `latest` from Docker Hub on the Pi Zero W (arm/v6 manifest `sha256:9e04b6e1361a`), 5 runs each:

| Test | before (`sha256:d4f1c67f0167`) | after (`sha256:9e04b6e1361a`) |
|---|---|---|
| The image's default command | SIGSEGV | starts ("Application startup complete", `/healthz` returns 200) and is still running at 60 s |
| Importing the fixed packages | `import charset_normalizer.cd`: SIGSEGV | `import charset_normalizer.cd, charset_normalizer.md, markupsafe, websockets`: exit 0 |

A static scan of the new arm/v6 image finds none of the four ARMv7 modules anymore; those three packages are now pure Python in it. All good on real ARMv6 hardware.

One correction to my report: I wrote that the module was "one of 8 such files". Of those 8 files, 4 came from wheels, as your PR says. The other 4 are Alpine's own `libdav1d` and `libtheora` libraries, which my scan still flags in the new image. They come from Alpine's packages, not your build. libdav1d checks the CPU at run time, and in my tests Alpine's libdav1d (from another image) decodes correctly on the Zero W. I haven't tested libtheora.
