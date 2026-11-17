# Proposal for protocol 1.4: libdav1d decode test, workstation benchmark limits

**Status: approved 2026-11-17, as protocol 1.4.** Changes found while building,
before any run:
- dav1d's switch for "no assembly" is `--cpumask 0`. `none` (written below
  originally) is not a valid value; `dav1d --help` in the armhf build lists `0`,
  `neon`, `dotprod`, and `i8mm`.
- Clips: the first encodes (`--cq-level=40`, then 16 with almost no texture) were
  only 11 to 23 KB, too little to exercise the decoder. The pattern got fine
  texture and stronger noise; final clips are about 900 KB each. Final settings:
  `aomenc --passes=1 --cpu-used=4 --end-usage=q --cq-level=16 --threads=1
  --kf-max-dist=15 --limit=30 --ivf`, plus `--bit-depth=10 --input-bit-depth=10`
  for clip B. The x86_64 decoder gives the same MD5 with and without assembly.

## 1. Why a decode test

C4 (`nginx:alpine`) ships `/usr/lib/libdav1d.so.7.0.0`, which declares
`Tag_CPU_arch=v7`. Disassembly (section 7) found mostly NEON code, which dav1d
selects at run time only when the CPU has NEON, plus 273 MOVW/MOVT instructions
that disassembly alone cannot place. Protocol 1.3 records C4 as "not executable"
because nothing in the image calls the library on its own. A decoder that uses the
**exact same library file** settles whether its code runs on ARMv6.

## 2. Facts checked so far (2026-11-17)

- C4's arm/v6 image is built on `alpine-minirootfs-3.24.4-armhf` (image config
  history, read from the scanner cache).
- Its apk database (`/lib/apk/db/installed`, top layer) lists `libdav1d 1.5.3-r0`,
  `musl 1.2.6-r3`, and `aom-libs 3.14.1-r0`, all `armhf`.
- SHA-256 of C4's `/usr/lib/libdav1d.so.7.0.0`:
  `293e261381f5691f3c2bdff5b40768bc998ccc4941cf5c07f404e0f62d3b4f4b`
  (read by streaming the layer blob; blob downloads do not count against Docker
  Hub's pull limit, and none showed a rate-limit header).
- Alpine v3.24 `main/armhf` still has `dav1d 1.5.3-r0` (the command-line decoder),
  which depends only on `so:libdav1d.so.7` and musl. `musl` there is still
  `1.2.6-r3`, so adding `dav1d` should not upgrade anything already in C4.
- Alpine v3.24 `main/x86_64` has `aom 3.14.1-r0` (the `aomenc` encoder) and
  `dav1d 1.5.3-r0`.

Still to check before use, never assumed: the exact `aomenc` and `dav1d` options
(from each tool's `--help` inside the built images), and whether Alpine's `aom` is
built with high bit depth support (needed for the 10-bit clip).

## 3. Test clips

- Input: a synthetic test pattern written by a small script in the repo
  (`lab/tools/make-y4m.py`: moving gradients, edges, and seeded noise, so every
  byte is reproducible), saved as Y4M.
- Encoded with `aomenc 3.14.1` in a pinned x86_64 Alpine 3.24 image on the
  workstation, single-threaded, fixed settings recorded in the repo:
  - **clip A:** 8-bit 4:2:0, 352x288, 30 frames
  - **clip B:** 10-bit 4:2:0, 352x288, 30 frames (dav1d's high bit depth code is
    built separately from its 8-bit code)
- Both clips (IVF files, a few hundred KB) are committed with their SHA-256. The
  committed files, not a re-encode, are the test input.
- **Reference result:** the MD5 of the decoded frames from x86_64 `dav1d 1.5.3`
  (`--muxer md5`). AV1 decoding is bit-exact by specification, so every platform
  must produce the same MD5. This checks correct output, not only "did not crash".

## 4. Test image

```
FROM nginx@sha256:4e57cc6f...f24f4        (C4, arm/v6 manifest, by digest)
RUN apk add --no-cache dav1d=1.5.3-r0
RUN sha256sum /usr/lib/libdav1d.so.7.0.0  must equal 293e2613...4f4b, or the build fails
COPY clip-a.ivf clip-b.ivf /clips/
```

- Built once on the workstation for `linux/arm/v6`, like the benchmark image;
  image digest and full package list recorded; copied to the boards with
  `docker save | docker load`. The boards need no network.
- The library under test is byte-identical to the one C4 ships. Only the
  `dav1d` program is added.

## 5. Test T3, decode

```
docker run --rm --init --network none --platform linux/arm/v6 \
  --entrypoint dav1d <test image> -i /clips/clip-X.ivf --muxer md5 -o -  [--cpumask 0]
```

- Two modes per clip: **auto** (dav1d picks its own code by CPU features) and
  **C only** (`--cpumask 0`, no assembly at all).
- 2 clips x 2 modes x 5 repeats, on every platform (P1 to P4, then the secondary
  CPUs). Time limit 600 s per run (the Zero W is slow).
- Outcomes as in section 6, plus **ok-wrong-output** when the run exits 0 but the
  MD5 differs from the reference.
- Expected: on P1 and P3, auto mode uses NEON. On P2 and P4, there is no NEON, so
  auto mode runs the C code and the non-NEON assembly. If P4 decodes both clips
  correctly in auto mode, the v7 tag on this library is a false positive for
  decoding. If it crashes, the 273 MOVW/MOVT are reachable.
- Limit, to state in the report: this covers the decoder paths these two clips
  exercise, not every possible stream. Also, nginx loads libdav1d only through its
  optional image filter module, so a Pi Zero running stock nginx:alpine would not
  touch it either way.

## 6. Workstation benchmark limits

The workstation runs the CPU and memory benchmarks (P1, P2, and the secondary
CPUs). They are short and capped so they cannot affect the rest of the machine:

- Every benchmark container gets `--memory 2g --memory-swap 2g --pids-limit 512`.
  `sysbench memory` uses a 1 MiB buffer per thread; it streams 2 GiB through it,
  it does not allocate 2 GiB.
- Before starting, `bench.py` refuses to run if available memory is under 8 GiB,
  the 1-minute load average is over 2, or the tier 1 scan is still running (it
  would also skew the results).
- Time: about 2 minutes per platform per repeat round; about 25 minutes for all
  6 workstation platforms. `cpu-all` uses all 16 threads for 10 seconds at a
  time. Normal desktop use during the run would skew the numbers, so I note
  whether the machine was idle.

## 7. Order

Unchanged from section 9: the secondary CPUs run after P4. T3 runs on each
platform after T1 and T2. For P1 to P3, already done, T3 runs as its own batch.

## 8. Housekeeping in the same version

- Remove the stale sentence in the protocol header saying benchmark tools still
  need approval (approved in 1.3).
- Section 8 still says tools "will be proposed as protocol version 0.2"; replace
  with a pointer to `proposals/tools-1.3.md`.
