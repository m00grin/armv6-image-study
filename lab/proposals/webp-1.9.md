# Proposal for protocol 1.9: confirm the libwebp prediction by running it (T10)

**Status: approved 2026-11-17 as protocol 1.9** (approval in chat: "Approve
1.9"). Written and committed (3f4299d) before any run of libwebp, and before the
test files below existed.

## 1. Why

T9 found, from code alone, that libwebp 1.5.0 in Raspberry Pi OS Trixie
(`libwebp7` 1.5.0-0.1) reports NEON as present on every ARM CPU, while Bookworm's
1.2.4 checks `/proc/cpuinfo` ([lab/osimages/README.md](../osimages/README.md)).
The prediction: decoding a WebP image on an ARMv6 CPU under Trixie runs NEON code
and gets SIGILL. This test checks the prediction on emulation and on hardware,
and checks that decoded output is correct wherever it does not crash.

What in a Lite image uses libwebp (read from the images, nothing run): in Trixie,
`libtiff.so.6` links `libwebp.so.7`; in Bookworm, `libtiff` and `libgd`. Anything
that decodes WebP-compressed TIFF, and every program a user installs that
decodes WebP (image viewers, Pillow, browsers, thumbnailers), goes through it.

## 2. Test program and files

- **Decoder:** a short Python script, `lab/webp/decode.py`, using only `ctypes`
  from the standard library against the system's `libwebp.so.7`: print
  `WebPGetDecoderVersion()`, decode the file with `WebPDecodeRGBA`, print width,
  height, and the MD5 of the pixels, exit 0. No packages are installed; both Lite
  images ship `python3` (3.13 in Trixie, 3.11 in Bookworm).
- **Files:** two deterministic images made with the same generator idea as T3
  (gradient, texture, and seeded noise, 256 × 256): **W1 lossy** (VP8, which
  goes through `VP8DspInit`) and **W2 lossless** (VP8L, through
  `VP8LDspInit`). Encoded once with `WebPEncodeRGBA` and `WebPEncodeLosslessRGBA`
  through `ctypes`, in the Bookworm environment under P1, and committed with their
  SHA-256 before any decode run. **Reference MD5:** the decode of each file under
  Bookworm on P1, recorded before the other runs.

## 3. Environments

- **E-trixie, E-bookworm (emulated):** container images made with `docker
  import --platform linux/arm/v6` from the root file systems T9 copied out of the
  two verified images, plus the script and files. Image IDs recorded. Nothing
  else is added or changed.
- **P3 (zero2w, ARMv7, NEON):** natively on the board's own Trixie install, as
  an ARMv7 control. `libwebp.so.7`'s SHA-256 on the board is recorded and
  compared with T9's.
- **P4 (Zero W, ARMv6):** natively on its freshly flashed Trixie 2026-10-06, the
  ground truth. Same hash comparison. If the board's libwebp differs from T9's
  (after an `apt upgrade`), both are recorded and the run says which one ran.

## 4. Runs (T10)

| Environment | Platforms | Files | Repeats |
|---|---|---|---|
| E-trixie | P1, P2 | W1, W2 | 5 |
| E-bookworm | P1, P2 | W1, W2 | 5 |
| zero2w native | P3 | W1, W2 | 5 |
| Zero W native | P4 | W1, W2 | 5 |

- Containers as in protocol section 5 (`--rm --init --network none`, workstation
  caps). Board runs one at a time, ready state checked (section 4). 60 s limit.
- Outcomes as section 6; for exit 0, the MD5 is compared with the reference
  (`ok` or `ok-wrong-output`).
- **T4 trace:** one run of E-trixie under P2 per file, with the T4 method, to
  record the faulting address and which libwebp function it is in.
- **Override check:** one run of E-trixie under P2 with the C path forced, by
  setting `VP8GetCPUInfo` to NULL through `ctypes` before decoding (the switch
  libwebp's source documents for turning NEON off). If that run decodes
  correctly, the crash is caused by the CPU-info answer and nothing else.

## 5. Expected, written before any run

- E-trixie: P1 `ok` for both files; **P2 `crash-sigill` for both**; P2 with the
  override `ok`.
- E-bookworm: `ok` on P1 and P2 for both files.
- P3: `ok` for both. **P4: `crash-sigill` for both.**
- Any other outcome is reported as found.

## 6. Afterward (not part of this protocol; each step needs its own OK)

If the prediction holds on P4:

- Read-only checks: the Debian and Raspbian bug trackers for libwebp, newer
  `libwebp` packages in Debian (trixie updates, testing, unstable), and the
  packaging's build rules for how NEON detection is configured.
- If it is not known or fixed: draft a bug report, and a patch to the packaging
  if the fix is in the build configuration, for you to review. Nothing is sent to
  anyone without your explicit OK.

## 7. Order

- E runs on the workstation can go after T7 finishes. Encoding the files and the
  reference decode come first and are committed.
- P3 and P4 runs go into the Zero W batch, after the board's baseline and
  P4:controls.
