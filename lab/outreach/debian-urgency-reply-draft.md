# Draft reply: Debian #1154426 (to Jeff Breidenbach, "Acknowledged. How urgent is this?", 2026-11-30)

Not sent. Send by hand from the mail client with Reply all (keeps
1154426@bugs.debian.org), never through the Gmail connector. Facts:
`libwebp-report-draft.md` (the report), `lab/webp/upstream-status.md`
(versions; Raspbian Trixie carries the same 1.5.0-0.1), T10 runs
`2026-11-18-webp-P4-2`, T13 `lab/webp/results-1.20.md`; checked 2026-11-30:
newest upstream tag is still v1.6.0, 129bfbabbeab is not in it.

Rechecked 2026-11-30 claim by claim: armhf needs ARMv7; the Zero W, Zero, and
Pi 1 share the ARM1176; T10 Trixie 1.5.0-0.1 SIGILL 10 of 10 (lossy and
lossless, `WebPDecodeRGBA`); T13 builds B (ef1ef5a8d2a9) and F (129bfbabbeab)
in a Raspberry Pi OS Trixie root file system, F ok 10 of 10 on the Zero W and
reports and uses NEON on the Zero 2 W; v1.6.0 does not contain 129bfbabbeab.
Softened two claims: "anything ... hits it" (only WebPDecodeRGBA tested) and
"only a trixie update" (Raspberry Pi could also patch it in its own archive).

---

Thanks! Not urgent for Debian itself, I'd say. There it needs an ARMv7 CPU without NEON (the Pi Zero is ARMv6, so it isn't one), and I haven't tested one.

The bigger impact is Raspberry Pi OS, which rebuilds your source package for ARMv6 (its Trixie has 1.5.0-0.1 too). On a Pi Zero W, WebPDecodeRGBA is killed by SIGILL on both a lossy and a lossless file, 10 of 10, and the Pi Zero and Pi 1 have the same CPU.

Upstream fixed it in 129bfbabbeab (2026-11-20), not in a release yet. I built that commit with CMake in a Raspberry Pi OS Trixie environment: it decodes both files on the Zero W, 10 of 10, where the commit before it crashes, and still uses NEON on a Zero 2 W. I haven't built it as a Debian package.

So picking up that commit or the next release would fix it, and a trixie update would reach Raspberry Pi OS Trixie users too. Your call on timing, of course.
