# Sent 2026-11-21 01:20 UTC (by the user, comment #4): comment on libwebp 587464232 with the T13 result

Facts from `lab/webp/results-1.20.md` (protocol 1.20). Send only after the
user approves the exact text.

> Thanks for the quick fix! I tested it on the hardware from the report.
>
> I built libwebp with CMake from 129bfbabbeab and from its parent
> (ef1ef5a8d2a9), in a Raspberry Pi OS Trixie root file system with its own
> gcc 14.2.0 (`-march=armv6+fp`, hard float), so the NEON sources need
> `-mfpu=neon`. The generated config.h now has `WEBP_HAVE_NEON_RTCD 1`.
> WebPDecodeRGBA on a lossy and a lossless file, 5 runs each:
>
> - Raspberry Pi Zero W (ARM1176, no NEON): parent SIGILL 10 of 10; fix
>   decodes 10 of 10, correct pixels, and `VP8GetCPUInfo(kNEON)` returns 0.
> - Raspberry Pi Zero 2 W (Cortex-A53, 32-bit Trixie): both decode 10 of 10,
>   and the fix still returns 1 for kNEON, so NEON stays on there.
>
> Thanks again!
