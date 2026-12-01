# Draft reply: Debian #1154426 (to Jeff Breidenbach, "Acknowledged. How urgent is this?", 2026-11-30)

Not sent. Send by hand from the mail client with Reply all (keeps
1154426@bugs.debian.org), never through the Gmail connector. Facts:
`libwebp-report-draft.md` (the report), `lab/webp/upstream-status.md`
(versions; Raspbian Trixie carries the same 1.5.0-0.1), T10 runs
`2026-11-18-webp-P4-2`, T13 `lab/webp/results-1.20.md`; checked 2026-11-30:
newest upstream tag is still v1.6.0, 129bfbabbeab is not in it.

---

Thanks! Not an emergency, I'd say.

On Debian itself it needs an armhf CPU without NEON, and I haven't tested one, so I can't say how many users that is.

The bigger impact is downstream. Raspberry Pi OS rebuilds Debian's source package for ARMv6 (its Trixie also has 1.5.0-0.1), and there the first WebP decode is killed by SIGILL on a Pi Zero W, 10 of 10. The Pi Zero and Pi 1 have the same CPU. Anything on those boards that decodes WebP through libwebp hits it.

Upstream fixed it in commit 129bfbabbeab (2026-11-20), which is not in a release yet (the newest is v1.6.0). Built from source with CMake on Raspberry Pi OS Trixie, that commit decodes correctly on the Zero W, 10 of 10, where the commit before it crashes, and it still uses NEON on a Zero 2 W. I haven't built it as a Debian package or on top of 1.5.0 or 1.6.0.

So picking up that commit, or the next upstream release, would fix it, and only a trixie update would reach Raspberry Pi OS Trixie users. When and how is your call, of course.
