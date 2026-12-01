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
Link checked 2026-11-30 (HTTP 200, commit message "Enable runtime NEON
detection in CMake when -mfpu=neon is needed"); its parent is ef1ef5a8d2a9,
T13's build B. "10 of 10" = 5 runs on each of the two files.

---

Thanks! Not urgent for Debian itself, I'd say. There it needs an ARMv7 CPU without NEON (the Pi Zero is ARMv6, so it isn't one), and I haven't tested one.

The bigger impact is Raspberry Pi OS, which rebuilds your source package for ARMv6 (its Trixie has 1.5.0-0.1 too). On a Pi Zero W, WebPDecodeRGBA is killed by SIGILL every time: 10 of 10 runs, 5 each on a lossy and a lossless file. The Pi Zero and Pi 1 have the same CPU.

libwebp upstream has already fixed the CMake build (not in a release yet):
https://chromium.googlesource.com/webm/libwebp/+/129bfbabbeabd361b7dc88cafaa73660c05d847a
I built that commit and its parent with CMake in a Raspberry Pi OS Trixie environment. On the Zero W, the parent crashes in all 10 runs and the fix decodes both files correctly in all 10. On a Zero 2 W the fix still uses NEON. I haven't built it as a Debian package.

So picking up that commit or the next release would fix it, and a trixie update would reach Raspberry Pi OS Trixie users too. Your call on timing, of course.
