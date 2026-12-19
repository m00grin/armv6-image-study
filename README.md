# armv6-image-study

**How many `linux/arm/v6` container images are quietly broken?**

Many multi-arch images publish a `linux/arm/v6` build for the Raspberry Pi Zero,
Zero W, and Pi 1. Many are built on x86 machines. Go cross-compiles for ARMv7
unless told otherwise, and QEMU, used to run the build's ARM steps, tells the
build it is running on an ARMv7 CPU, so pip installs ARMv7 wheels. The image
builds, CI passes, and the first time anyone runs
it on real ARMv6 hardware, a compiled module crashes with "Illegal instruction"
or a segmentation fault. In a test on the real CPU, one instruction
even ran as a different one and gave a wrong result without any error.

This repository holds a read-only scanner that finds such images without pulling
or running them, the dataset it produces, the lab records of the tests on
emulation and on a real Raspberry Pi Zero W, and the write-up.

New to the topic? Start with the [plain-language summary](docs/summary.md).
The full write-up is the [report](docs/report.md).

## Status: released (version 1.0.0, 2026-12-18)

All tests are done: the validation extension (protocol 1.17), the claim
coding (T12), checks of a build-tool fix (protocols 1.18 and 1.19), a check of
libwebp's upstream fix on the boards (protocol 1.20), and a fix for
open-web-calendar built and run on the boards (protocols 1.21 and 1.22).

- Static scan: 516 of 1,685 arm/v6 tags (30.6%) contain a runnable ARMv7
  file, and 25 more are built for another architecture: 541 (32.1%) statically
  broken ([analysis](analysis/out/tier1-analysis.md)). That mostly overcounts
  failures: many are libraries that check the CPU at run time.
- On a real Pi Zero W, 29 of 30 images that crash under QEMU's arm1176 model
  also crash, and 16 of 16 clean images run
  ([T11](lab/validation/t11-analysis.md)).
- Two patterns account for most tags that crash: Go built without `GOARM` (95 of the 138
  tags that crash under QEMU arm1176) and ARMv7 Python wheels (33), the
  pattern a build under QEMU's default CPU produces ([causes](analysis/out/causes.md),
  exploratory).
- A controlled build shows the wheel cause: the same Dockerfile gives an ARMv7 wheel
  under QEMU's default CPU and an ARMv6 build under `QEMU_CPU=arm1176` or on
  the Pi itself ([T6](lab/build/t6-results-1.15.md)).
- QEMU's arm1176 model differs from the real CPU in both directions
  ([report](docs/report.md), section 3.2.4).
- Disclosure: 24 maintainers contacted on 2026-11-18, and 9 more projects on
  2026-11-24 for images a later test confirmed. By 2026-12-18, 13 of the first 24
  projects acted (11 fixed their build, 2 dropped `linux/arm/v6`) and 5 of the
  9 second-round projects fixed theirs (4 within a week, backrest on 2026-12-06); 12 fixed images run on the Zero W (by 2026-12-18)
  ([responses](lab/outreach/responses.md)). 4 of 39 suggested fixes were
  wrong and were corrected in public
  ([fix audit](lab/outreach/fix-audit-2026-11-24.md)). Upstream: libwebp fixed its CMake
  build (the fix runs on the Zero W, [T13](lab/webp/results-1.20.md)); reports
  also went to Raspberry Pi OS, Debian (#1154426), Docker's docs (an outside
  contributor opened the fix, docker/docs#26675), and the build tools:
  BuildKit (moby/buildkit#7447, with a patch tested on the Zero W) and binfmt
  (tonistiigi/binfmt#372, QEMU's CBZ and IT fix).

## Why this study exists

I found this bug in my own project. [ph-intercept][phi] 1.5.4 shipped an arm/v6
image with the ARMv7 build of MarkupSafe (wheel tag
`cp314-cp314-musllinux_1_2_armv7l`). It passed every check I had, because none of
them ran on an ARMv6 CPU. Release 1.5.5 fixed it by building MarkupSafe from
source on arm/v6 ([changelog][phi-changelog], [fix][phi-fix]). If it happened to
me with one dependency, it is likely happening elsewhere, and nobody has counted.
This study counts.

The scanner's first test is that case: it must flag 1.5.4 and pass 1.5.5. It does
([pilot results](docs/pilot.md)).

## How it works

For each image the scanner:

1. Reads the image index from the registry with an anonymous token (Docker Hub,
   GHCR, or any OCI registry) and picks the `linux/arm/v6` manifest.
2. Streams each layer and reads it as a tar archive in memory. Nothing is written
   to disk except small JSON summaries, and nothing is executed.
3. Applies the layers in order, including deletions, to get the final file tree.
4. Reads the ELF header and the `.ARM.attributes` section of every executable and
   shared library. These build attributes record the CPU the compiler targeted.
   Go binaries have no such section, so for those it reads `GOARM` from the build
   info Go embeds (the same data `go version -m` prints).
5. Traces where each file came from: a Python wheel (using `*.dist-info/RECORD`
   and the wheel tag in `WHEEL`), a Node addon, the distro, or the app.
6. Follows the image's `Entrypoint` and `Cmd` to check whether the container can
   start at all.

### Verdicts per file

The Pi Zero, Zero W, and Pi 1 use the ARM1176JZF-S: ARMv6KZ, VFPv2, no Thumb-2, no
NEON.

| Verdict | Meaning |
|---|---|
| `incompatible` | Baseline (`Tag_CPU_arch`) is v6T2, v7, or newer. Counted as broken. |
| `mixed` | ARMv6 baseline, plus code marked Thumb-2, NEON, or VFPv3. This is how code that checks the CPU at run time looks. Reported, not counted as broken. |
| `compatible` | ARMv6 or older, nothing newer marked. |
| `unknown` | No build attributes and no Go build info. |
| `wrong-arch` | Not 32-bit ARM at all. Counted as broken. |

For Go binaries, `GOARM=5` or `6` is compatible and `GOARM=7` is incompatible.

### Verdicts per image

| Status | Meaning |
|---|---|
| `broken-at-start` | A file the default command needs to start is broken. |
| `broken-on-use` | It starts, but some module or tool is broken and fails when used. |
| `clean` | No broken files. |
| `no-armv6` | The image does not publish `linux/arm/v6`. |
| `single-platform` | The tag has no multi-platform index, so no arm/v6 variant to read. |
| `error` | The scan failed (the error is recorded). |

## Usage

Python 3.10 or newer, standard library only. `zstd` is needed for zstd layers.

```bash
python3 -E -s scan.py ghcr.io/m00grin/ph-intercept:1.5.4
```

```bash
python3 -E -s scan.py --list data/pilot.txt
```

```bash
python3 -E -s -m armv6scan.summarize results data/pilot
```

Building the sample:

```bash
python3 -E -s -m armv6scan.candidates collect
```

```bash
python3 -E -s -m armv6scan.candidates select
```

```bash
python3 -E -s -m armv6scan.github
```

```bash
python3 -E -s -m armv6scan.freeze --tier 1 --min-pulls 100000
```

The scan and the analysis:

```bash
python3 -E -s scan.py --list data/tier1-sample.txt --out results/tier1 --cache cache
```


```bash
python3 -E -s -m armv6scan.enrich --results results/tier1 --cache cache --out results/tier1-enriched
```

```bash
python3 -I analysis/analyze.py --out analysis/out
```

```bash
python3 -E -s analysis/causes.py --out analysis/out
```

Tests:

```bash
python3 -E -s -m unittest discover -s tests -t .
```

An optional Docker Hub login raises the limits. Put a personal access token in
`~/.config/armv6-image-study/dockerhub.env` (`chmod 600`) as `DOCKERHUB_USERNAME=`
and `DOCKERHUB_TOKEN=` lines. The scanner reads it and never prints or stores it.

Per-image results go to `results/`, layer summaries to `cache/`. Neither is in
git: the study's own `results/` and `cache/manifests/` are in the Zenodo record. The scanner stops
before Docker Hub's anonymous limit runs out (it reads the `ratelimit-remaining`
header) and a rerun picks up where it left off.

## Limits

- Build attributes record what the compiler was told to target, not every
  instruction in the file. Files with hand-written assembly can be marked v7 while
  only using it behind a CPU check. A validation set of flagged and clean images
  was run on a real Pi Zero W (T11 and its extension); not every flagged file is
  confirmed on hardware.
- Go binaries built before Go 1.18 have no readable build settings and are reported
  as unknown.
- Only the default tag of each image is scanned unless a list says otherwise.

## Documents

- [Study plan](PLAN.md)
- [Related work](docs/related-work.md)
- [Pilot results](docs/pilot.md)
- [Analysis plan](docs/analysis-plan.md), fixed before the scan finished
- [Test protocol](lab/PROTOCOL.md) and its [amendments](lab/proposals/), each
  committed before the runs it governs
- [Lab notebook](lab/NOTEBOOK.md): every run, correction, and error
- [Report](docs/report.md) and its [checklist](docs/report-checklist.md)
- [AI use](docs/ai-use.md)

## Disclosure

Results are reported in aggregate. The maintainers of images confirmed broken
on a real Pi Zero W were contacted publicly, with the evidence and a suggested
fix, at least 24 days before the report named the image. Images were not
reported where the tag no longer publishes `linux/arm/v6`, the project is
archived or dormant, or there is no public channel (report section 4). The
dataset lists every scanned tag and its verdict.

## Data not in git

The Zenodo record holds what is too large for git or needed to rerun the
analysis, each with its SHA-256: the scan results (`results/`), the image
manifests `analysis/analyze.py` needs (`cache/manifests/`), the raw registry API
responses (`data/raw/`; the Docker Hub file is a repaired copy, see the notebook, 2026-12-19), the T12 group key (`cache/claims/key.json`), and the
saved lab images (`lab/tools/images/`, which rebuild from the committed
Dockerfiles). Other people's README and Docker Hub texts are not published.

## Citing

Michael Ugrin, "How many arm/v6 container images are quietly broken?",
version 1.0.0, 2026-12-18. doi: [10.5281/zenodo.25404219](https://doi.org/10.5281/zenodo.25404219).

See also [`CITATION.cff`](CITATION.cff).

## License

Copyright 2026 Michael Ugrin.

- **Code** (every Python, shell, assembly, and Go source file and every
  Dockerfile, wherever it is in the repository): MIT ([LICENSE](LICENSE)).
- **Everything else**, including the report, the summary, `data/`, `docs/`,
  `results/`, and the records in `lab/`: CC BY 4.0
  ([LICENSE-CC-BY-4.0](LICENSE-CC-BY-4.0), https://creativecommons.org/licenses/by/4.0/). You may share and adapt it
  for any purpose, if you credit the study (see [Citing](#citing)).
- The patches to other projects (`lab/owc/*.patch`,
  `lab/emulation/buildkit-qemu-cpu.patch`) are offered under the license of the
  project each one changes.

Other people's README and Docker Hub texts are not included (only their URLs
and hashes).

[phi]: https://github.com/m00grin/ph-intercept
[phi-changelog]: https://github.com/m00grin/ph-intercept/blob/main/CHANGELOG.md
[phi-fix]: https://github.com/m00grin/ph-intercept/commit/aec7f44
