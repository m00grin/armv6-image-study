# How many arm/v6 container images are quietly broken? (second draft)

**Status:** second draft, 2026-11-19, updated 2026-11-24 (disclosure
outcomes, protocol 1.20, test table and definitions, causes, related
work, an availability statement, and the second disclosure round),
2026-11-29 (disclosure outcomes to that date and the audit of posted fixes), 2026-12-03 (qd), 2026-12-06 (qd's release, backrest), 2026-12-13
(regclient's and backrest's releases), 2026-12-15 (ownfoil), and 2026-12-17 (an independent pre-release audit). Every number comes from a committed record, named
next to it, or from the scan data released with the study. Structure follows the three model studies in
`docs/reporting-guides.md` section 2 (reading notes there). Checked against
`docs/report-checklist.md`; links checked 2026-11-23 and 2026-12-17.

## Abstract

Container images published for `linux/arm/v6` are meant for the Raspberry Pi
Zero, Zero W, and Pi 1, whose ARM1176 CPU cannot run ARMv7 code. I scanned
1,685 popular arm/v6 tags from Docker Hub, GHCR, and Quay. In 516 (30.6%) I
found ARMv7 code that can run, and 25 more are built for another architecture
altogether; together, 541 (32.1%) are statically broken. On a real Pi Zero W,
a validation set puts the share whose flagged code crashes when it is loaded
at 8.9% to 26.8% under two model scenarios (half of the 30 flagged validation
images also crashed at startup); many of the ARMv7 files are libraries that check the CPU
first. Two patterns account for most of the tags that crash (an exploratory
count): Go binaries cross-compiled without `GOARM`, which defaults to ARMv7
(95 of the 138 tags that crash under QEMU's ARMv6 model), and ARMv7 Python
wheels (33 of 138), which pip installs when the build reports an ARMv7 CPU, as
QEMU's default CPU does. In a controlled build, the same Dockerfile gives a
broken image under QEMU's default CPU and a working one under its ARMv6 model,
and BuildKit changed to request that model for arm/v6 builds produces an image
that runs on the board. A CMake build of libwebp that lost its NEON check is a
third cause. QEMU's default CPU also hides all of this in testing, its ARMv6
model differs from the real CPU in two ways, and the real CPU can silently
compute the wrong result. Repositories whose images crash are not more likely
to claim ARMv6 support, if anything less (18.1% against 29.6% for the other
two sampled groups together). Maintainers of 7 of 24
affected projects acted within two days of being told (13 by 2026-12-15),
and libwebp fixed its build within two days of my report; the fix runs on the Zero W.

## 1. Introduction

The ARM1176JZF-S implements ARMv6KZ: no Thumb-2, no NEON, and VFPv2 only. An
image labeled arm/v6 can still hold ARMv7 code, and when that code runs, the
program is killed or, as section 3.2.4 shows, keeps going with a wrong result.

I found this in my own project. Release 1.5.4 of ph-intercept shipped an
arm/v6 image whose MarkupSafe module came from a `musllinux_1_2_armv7l` wheel
(a prebuilt Python package for ARMv7), which the Pi Zero cannot run [1], [2],
[3]. On the Zero W, importing that module kills Python with SIGSEGV (control
C1, `lab/runs/2026-11-17-P4-1`, 5 of 5). My CI (continuous integration, the
automated builds and tests that run on every change) built and tested the
image under QEMU, an emulator that runs ARM code on an ordinary x86-64
computer. QEMU's default CPU accepts ARMv7 code, so the tests passed. I found
the problem by inspecting the image's compiled files, not from a crash.

Large studies of Docker Hub have measured vulnerabilities [4], storage and
deduplication [5], and development practices [6]; Gkikopoulos et al. studied
images' dependence on special hardware [7]. None looks at whether an image
can run on the CPU its platform label names.

Pieces of the problem are known. Python's musllinux wheel tags follow the
machine name the system reports [8], and a PyPI discussion notes how little
that name says about what Raspberry Pi software needs [9]; piwheels publishes
its Raspberry Pi wheels as `armv6l`, with exceptions built for newer Pis [10].
A 2021 Stack Overflow question reports `armv7l` inside an arm/v6 container
under QEMU; the answer offers `QEMU_CPU=arm1176` for anyone who needs an ARMv6
CPU but expects no harm,
since ARMv6 software runs on an ARMv7 CPU [11]. The harm comes when a build
reads that name. A 2018 Docker issue reports a Pi Zero pulling an image it
could not run [12]. What is new here is a count across popular images,
validation on a real ARMv6 CPU, a controlled build that isolates a cause, and
the ways QEMU's ARMv6 model differs from the real CPU.

This study asks:

- **RQ1:** How many arm/v6 images contain ARMv7 code? (static scan)
- **RQ2:** Does that code fail, under emulation and on a real ARMv6 CPU?
- **RQ3:** How does it get there?
- **RQ4:** Do the images say they support ARMv6?

## 2. Study design

The study combines repository mining (a static scan of published images),
controlled experiments on emulators and real boards, and a content analysis
of project documentation. Mining fits RQ1 because the question is what the
published images contain, which the images themselves answer without relying
on what maintainers believe they ship. Every test was written into the
protocol with its expected outcomes and committed before it ran. A few
analysis rules were set after seeing data (the T7 rerun rule in 1.10, T11's
rule for images with an infrastructure failure on one side, 1.13's CPU-fault rule
(after the first board batch, before T11 ran on the board), the re-push rule, and
1.13.1); the notebook records each. The protocol
began at version 1.0 and grew by numbered amendments to 1.22
(`lab/PROTOCOL.md`; most have a proposal in `lab/proposals/`), so "protocol 1.17"
below means that amendment. The tests are T1 to T14 (2.4). Misses are kept and
described, not rerun. The lab notebook (`lab/NOTEBOOK.md`) records every run, correction, and error. Times
are UTC.

### 2.1 Data collection

Docker Hub is the default registry; GHCR and Quay are the two other public
registries that host many multi-platform images. Docker Hub was searched and
Quay's 1,000 most popular repositories listed; GHCR has no search, so its images were found through the GitHub
workflows that push them. Other registries were left out.

| Step | When (2026) | Result | Record |
|---|---|---|---|
| Candidates: 181 Docker Official Images, 146 Docker Hub searches, listings of 19,963 publishers, the 1,000 most popular Quay repositories, and 952 images pushed by GitHub workflows that name `linux/arm/v6` (code search, repositories with 50+ stars) | Nov 16 about 23:07 to Nov 17 01:20 | 561,179 candidates | `data/candidates.csv`, `data/candidates-github.csv` |
| Selection: a `linux/arm/v6` entry in the index, and for Docker Hub at least 100,000 pulls (GHCR has no pull counts; GitHub rows use the star cutoff, Quay rows are kept) | Nov 17 01:22 to 02:56 | 1,496 repositories, 1,819 tags | `data/sample.csv` |
| Freeze, tier 1: per repository `latest`, newest stable release, and the Alpine tag, pinned by digest; 105 rows under the pull cutoff (a parser bug, fixed) moved out | Nov 17 03:01 | 1,714 tags in 1,402 repositories | `data/tier1-sample.csv` |
| Scan of every ELF file in each arm/v6 image, by registry API, never pulled into Docker | Nov 17 04:17 to 10:05 | 1,714 results; 29 excluded (6 `no-armv6`, 23 `single-platform`) | `analysis/out/tier1-analysis.md` §1 |

Two acquisition problems were found and fixed during the scan, both recorded
in the notebook (2026-11-17). Docker Hub's pull limit was handled by waiting,
and for 3 tags by fetching what it could through `mirror.gcr.io`, with every
object checked against its digest. Python's stream reader can silently return too few files from
gzip layers with several members (shown in `tests/test_multigzip.py`); in the
scan it raised an error in one image. All 7,170 unique layers were audited: one
layer, in one image, had several members, and that image was rescanned with
the fix (scanner 0.3.0).

"Tier 1" is the frozen sample above. Before its scan, the scanner was checked against a known answer: it
flags ph-intercept 1.5.4's MarkupSafe module and finds 1.5.5 clean
(`docs/pilot.md`).

### 2.2 The analyzed tags

| | Count |
|---|---|
| Tags analyzed | 1,685 |
| Repositories | 1,380 |
| Docker Official Images / other Docker Hub / GHCR and Quay (tags) | 41 / 1,370 / 274 |
| Tags found through GitHub workflows | 315 |
| Median pulls of the frozen repositories | 602,450 |
| Repositories with 1M+ / 100M+ pulls (frozen) | 494 / 66 |

Sources: `analysis/out/tier1-analysis.md` §2, notebook 2026-11-17 03:01.

### 2.3 The measure

The scanner (`armv6scan/`, 29 tests in `tests/`) reads the build attributes
that the compiler records in every ELF file (Linux executables and shared
libraries), and Go's build information, and gives each file a verdict:
`incompatible` (built for a CPU newer than ARMv6KZ, such as ARMv7, or Go with
`GOARM=7`), `mixed` (built for ARMv6 but also marked as holding Thumb-2, NEON,
or VFPv3 code, the pattern of code chosen at run time by a CPU check),
`unknown` (no attributes to judge by), or `compatible`. The instructions
themselves are checked separately, by disassembling incompatible files
(`lab/PROTOCOL.md` section 7). Only runnable files count (executables and
shared objects, not firmware). Files for another architecture are handled
apart (`docs/analysis-plan.md` section 4): 26 tags are mislabeled (entrypoint
for another architecture, or such files outnumber 32-bit ARM ones), and 105
have bundled foreign files, reported but not counted. A tag is **statically
broken** if a runnable file is incompatible or the image is mislabeled;
**broken at start** if the entrypoint, its interpreter, or the loader is
incompatible, or the image is mislabeled (26 of the 99). Below, an incompatible file and a statically broken tag are
called **flagged**. The rules and units were fixed in
`docs/analysis-plan.md` before the scan finished. The measure's validity is
tested in RQ2.

Units: RQ1 reports tags, with repositories as a check; RQ2 and RQ3 use images
(one arm/v6 manifest digest, tested once however many tags share it); RQ4 uses
repositories.

### 2.4 Platforms

| ID | Platform | CPU |
|---|---|---|
| P1 | workstation, QEMU 8.2.2 user mode, default CPU | emulated, ARMv7 and later |
| P2 | the same, `QEMU_CPU=arm1176` | emulated ARMv6KZ |
| P3 | Raspberry Pi Zero 2 W, 32-bit Raspberry Pi OS | Cortex-A53 (positive control) |
| P4 | Raspberry Pi Zero W, Raspberry Pi OS 13 | ARM1176JZF-S (ground truth) |

Every platform runs the same bytes: the arm/v6 manifest, pulled by digest.
Containers run with `--network none`, one at a time on the boards, 5 runs per
test, after ready-state checks (temperature, throttling, load). A program
that hits an instruction its CPU lacks is stopped by a signal, usually SIGILL
(illegal instruction); on the ARM1176 it can also be SIGSEGV (invalid memory
access, 3.2.4). The protocol also counts SIGBUS and SIGTRAP as CPU faults, but
neither occurred. The tests:

| Test | What it does | Protocol |
|---|---|---|
| T1 | Starts the image's own command (30 s limit; 60 s in T7 and T11) | 1.0 |
| T2 | Loads one flagged file directly: a Python import or `--version` (120 s) | 1.0, 1.1 |
| T3 | Decodes AV1 video with libdav1d and checks the output against a reference | 1.4, 1.5 |
| T4 | Traces which instructions of a file actually run, under QEMU | 1.5 |
| T5 | Probes: tiny programs that each run one instruction | 1.5, 1.13, 1.14 |
| T6 | The build experiment: one Dockerfile built four ways (3.3.1) | 1.5, 1.15 |
| T7 | T1 under P1 and P2 for every flagged tag and 10% of clean ones | 1.6 |
| T8 | Reads public build files and issues for intent to support ARMv6 | 1.7 |
| T9 | Scans the Raspberry Pi OS Bookworm and Trixie images | 1.8 |
| T10 | Decodes WebP with the libwebp of each OS, to test T9's finding | 1.9, 1.16 |
| T11 | Validation set: 66 images from T7 on P4 and P2, extended at random in 1.17 | 1.11, 1.17 |
| T12 | Two coders rate how clearly each repository claims ARMv6 support | 1.12 |
| T13 | Runs libwebp's upstream fix and the commit before it on all four platforms | 1.20 |
| T14 | Builds a proposed open-web-calendar fix and runs it on emulation and the boards | 1.21, 1.22 |

Amendments 1.18 and 1.19 test QEMU versions and a changed BuildKit, as
builds B5 to B7 (3.3.1).

### 2.5 Statistics

Proportions get Wilson 95% intervals, differences of proportions Newcombe's
method 10, and agreement Cohen's kappa. All three assume independent units.
Tags of one repository, and repositories of one owner, are not independent
(re-pushed copies, one owner's many images); the repository-level and
re-push sensitivity rows in 3.1 show how much that matters.

### 2.6 Use of an AI assistant

Most of the work was done with Claude (Anthropic), model Claude Opus 5.5,
through Claude Code. Under my direction it wrote the code, ran the commands,
drafted the documents, and searched for sources; I set the questions, approved
every protocol and every contact with a maintainer, typed every password, and
checked the results. Through the GitHub command-line login and the Gmail
connection I had set up, it posted the approved first-round reports and five
upstream reports (one by email) and read GitHub; I filed the libwebp report,
posted the second round, and posted every later reply myself. In the content analysis (RQ4) a separate
Claude session coded all repositories (coder A) and I coded a random 40 blind
(coder B). Errors the assistant made, and those caught in review, are in the
notebook. Details: `docs/ai-use.md`.

## 3. Results

### 3.1 RQ1: ARMv7 code in arm/v6 images

From `analysis/out/tier1-analysis.md`:

| Group | Broken at start | Broken (either level) |
|---|---|---|
| All tags (1,685) | 99, 5.9% (95% CI 4.8 to 7.1) | 541, 32.1% (29.9 to 34.4) |
| Docker Official Images (41) | 1, 2.4% (0.4 to 12.6) | 5, 12.2% (5.3 to 25.5) |
| GHCR and Quay (274) | 20, 7.3% (4.8 to 11.0) | 101, 36.9% (31.4 to 42.7) |
| Repositories (1,380) | | 449, 32.5% (30.1 to 35.1) |

- By where the incompatible file came from, the largest group is distribution
  packages (`system`, 352 tags), mostly Alpine (269). Many of these are
  libraries that check the CPU at run time and use their ARMv7 code only when
  the CPU has it, so "statically broken" mostly overcounts "fails". RQ2
  measures the gap. It can also miss: Raspberry Pi OS's crashing libwebp
  (3.3.3) is a `mixed` file, and one clean control turned out to be an amd64
  image the scanner did not class as mislabeled (3.2.2).
- Python wheels: 567 incompatible files in the scanned tags come from Python
  wheels, from 42 distinct distribution versions; the most common wheel platform
  tag is `musllinux_1_2_armv7l` (512 of the 605 tags these files carry; a file
  can carry more than one).
- Sensitivity: without re-pushed copies (tags with exactly the same arm/v6
  layers as a more-pulled tag of another owner) 31.8%; tags updated in the
  12 months before the freeze, where known (721), 37.6%; without GitHub-sourced tags 30.8%.

### 3.2 RQ2: does it fail?

#### 3.2.1 Under emulation (T7)

Of the 541 statically broken tags, **138 crash with SIGILL at startup** in all
5 runs under QEMU arm1176 and never under the default CPU, including 56 of the
99 broken at start. None of the 114 clean controls (a random 10% of clean
tags) did. Of the 26 mislabeled tags, 25 cannot be tested by emulation on an x86-64
host; the 26th, `ghcr.io/joshuar/go-hass-agent:latest`, has an x86-64 userland
but a 32-bit ARM entrypoint, which crashes under arm1176 and is among the 138 (`lab/runs/2026-11-17-sweep-1/`, `-sweep-2/`).

#### 3.2.2 On the Zero W (T11 and its extension)

T11 ran a stratified set of 66 images from T7 on the Zero W. Its extension
(protocol 1.17) added a random 30 flagged images (each with a flagged file T2
can load) and 30 clean ones, so that the results could be applied to the whole
scan (3.2.3) (`lab/validation/t11-analysis.md`, `t11ext-analysis.md`).

| | T11 | Extension (1.17) |
|---|---|---|
| Images compared, P2 against P4 | 58 | 55 |
| Agreement on CPU fault (SIGILL, SIGTRAP, SIGBUS, or SIGSEGV not seen on P1) | 55, 94.8% (85.9 to 98.2) | 53, 96.4% (87.7 to 99.0) |
| Cohen's kappa | 0.895 | 0.926 |

The comparison first registered (protocol 1.11) counted SIGILL only. The first
board batch showed that real ARMv6 faults also arrive as SIGSEGV and others,
so protocol 1.13 widened it to any CPU fault before T11 ran on the board. By
the original rule, T11's agreement is 47 of 58 (81.0%, 69.1 to 89.1), kappa
0.626, and 22 of the 30 images that crash under QEMU arm1176 get SIGILL on the
board (`t11-analysis.md` section 2).

- **Flagged files fail on the real CPU:** loaded directly (T2), 25 of 30 (83.3%,
  95% CI 66.4 to 92.7) give a CPU fault. In T11, 29 of 30 images that crash
  under QEMU arm1176 also crash on the board.
- **Clean images do not:** 46 of 46 compared run without a CPU fault (100%,
  92.3 to 100). Four more T11 clean controls could not be compared (Docker
  could not start them on one side or both); one of them, `brimstone/blinktd`,
  is an amd64 image under an arm/v6 label that the scanner did not catch.
- No image had mixed outcomes over its 5 runs.
- **Every disagreement is explained.** In the extension, two images could not
  start on the workstation at all (Docker refused them: "does not provide the
  specified platform") and crash on the board; among images that ran on both,
  P2 and P4 agree on every one. In T11: netalertx's `python3` carries file
  capabilities that the real kernel refuses under Docker's defaults and this
  workstation's QEMU binfmt entry (registered without the `C` flag) does not
  apply; trilium-cn and mediatracker get SIGILL on the
  real CPU at a CBZ that QEMU runs (3.2.4).
- The prediction registered with the CPU-fault rule (protocol 1.13; 1.17 for
  the extension), that P4 and P2 agree on every image, was therefore **not
  met** in either set, by 3 and 2 images.

#### 3.2.3 How many tags fail when the flagged code is loaded

Applying these rates to the scan (the share of flagged files that fail, 25
of 30, and of clean images that run, 46 of 46; analysis plan section 5, made
concrete in protocol 1.17) gives two model scenarios, not a confidence
interval: **8.9% to 26.8%** of the 1,685 tags fail, against the static 32.1%.
Here a tag fails if its flagged code is killed by a CPU fault when loaded,
the outcome T2 measures. That is not always a failure at startup: the
image's own command (T1) crashed on the Zero W in 15 of the 30, and of the
other 10 whose loaded file crashed, 8 ran or exited 0
(`t11ext-analysis.md` section 5).
The lower scenario applies the failure rate only to the 179 flagged tags whose
flagged file can be loaded in one line, and counts the rest as working; the
upper applies it to all 541 flagged tags. With the rate's interval ends the
range is 7.1% to 35.0%. The width is the flagged code that loading one file
cannot reach. The 26 mislabeled tags were left out of the draws as planned;
the upper scenario gives them the measured rate, and the lower counts them as
working. If all of them fail (mostly built for another architecture), the
scenarios become 10.4% to 27.0% (exploratory).

#### 3.2.4 Where QEMU arm1176 and the real ARM1176 differ

1. **QEMU traps Thumb-2 code that the real CPU runs, wrongly.** Before
   Thumb-2, Thumb BL is two 16-bit halves, and an unpaired half is
   UNPREDICTABLE [13, A7.1.17]: the architecture leaves the result to each
   CPU. Every 32-bit Thumb-2 instruction starts with a halfword that looks
   like one. QEMU treats it as undefined and stops the program; the ARM1176
   runs the halves.
   - A one-instruction probe, `add.w r0, r0, #1` with r0 = 0, exits 1 on P1
     and P3, gives SIGILL on P2, and **exits 0 on P4**: the add never happened
     and nothing reported an error (`lab/probes-1.13/`; runs
     `lab/runs/2026-11-18-probes113-*`).
   - In real images, QEMU's SIGILL is often a SIGSEGV on the board: 9 of the
     23 images that fault on both in the extension. These 9 were not diagnosed
     one by one (exploratory). In two control images, fault registers from a
     diagnostic run put the crash at the first instruction of `frame_dummy`
     (startup code that GCC links into programs and libraries), in Thumb
     state, exactly as this reading predicts
     (`lab/runs/2026-11-18-faultdiag-P4-1`, not a result run).
2. **QEMU runs 16-bit ARMv6T2 instructions that the real CPU traps.** CBZ,
   CBNZ, and IT are UNDEFINED in ARMv6 Thumb [13, A6.8], but QEMU 8.2.2 decodes
   them anyway (CBZ and IT were probed; CBNZ shares CBZ's encoding and its
   fix [14]).
   - Probes: CBZ and IT exit 1 on P1, P2, and P3, and give **SIGILL on P4**
     (`lab/probes-1.14/`; runs `lab/runs/2026-11-18-probes114-*`).
   - Fixed upstream in QEMU 11.0.5 and 11.1.2 [14], but not in 10.2.x, in
     `tonistiigi/binfmt:latest` (the image that installs QEMU for Docker
     builds; 10.2.3, the default of `docker/setup-qemu-action`, the standard
     GitHub Actions step for it), or in Ubuntu 24.04's 8.2.2
     (`lab/outreach/qemu-cbz-it-status.md`). Run directly under `arm1176`,
     binfmt's 10.2.3 and 11.0.2 run both, and upstream 11.1.2 traps both,
     as P4 does (protocol 1.18, `lab/emulation/results-1.18.md`).
3. **Other QEMU ARMv6 models do not help.** arm1136 and arm11mpcore match
   arm1176 on every control and probe; arm1136-r2 cannot start these images at
   all (`lab/sweep/secondary-1.14.md`).

### 3.3 RQ3: how ARMv7 code gets in

Two patterns account for most of the tags that crash
(`analysis/out/causes.md`; exploratory, since this split was not
pre-registered):

| Tags | Go with `GOARM=7` | ARMv7 Python wheel | Other |
|---|---|---|---|
| Statically broken (541) | 106 (20%) | 60 (11%) | 375 (69%) |
| Crash in T7 (138) | 95 (69%) | 33 (24%) | 10 (7%) |

No tag has both. "Other" is mostly distribution packages, many of which check
the CPU at run time and do not crash (3.3.3), plus the 26 mislabeled tags. Of
the 34 images confirmed broken on the Zero W that I reported (section 4), 21
are Go and 7 are Python wheels (`lab/outreach/disclosure-plan.md` section 5);
one of the 7, netalertx-dev, failed on the board for another reason (file
capabilities, 3.2.2) before its ARMv7 code ran. All 33 wheel tags in T7 carry
`armv7l` wheel tags, the pattern a build under QEMU's default CPU produces
(3.3.1), but where each of these images was built was not checked; a native
ARMv7 or 64-bit ARM build machine can report the same.

#### 3.3.1 Building under QEMU's default CPU (T6)

One Dockerfile (`python:3.14-alpine` by digest, `pip install markupsafe==3.0.4`
with pip limited by hash to two files, the ARMv7 wheel and the source), built
four ways
(`lab/build/t6-results-1.15.md`):

| Build | `uname -m` | pip installed | On the Zero W |
|---|---|---|---|
| B1, QEMU default CPU | `armv7l` | the `musllinux_1_2_armv7l` wheel | SIGSEGV, 5 of 5 |
| B2, QEMU arm1176 | `armv6l` | the source, built | runs, 5 of 5 |
| B3, QEMU default, `PIP_NO_BINARY` | `armv7l` | the source, built | runs, 5 of 5 |
| B4, natively on the Zero W | `armv6l` | the source, built | runs, 5 of 5 |

B1 and B2 differ only in the CPU the build runs on: QEMU's default reports
`armv7l`, pip believes it, and the ARMv7 wheel goes into the arm/v6 image. All
16 cells (4 builds on 4 platforms) matched the outcomes written before the
build.

The fix can live in the build tool. Setting `QEMU_CPU=arm1176` for every step
from its start (B5, protocol 1.18) gives B2's result: the source build, which
runs on the Zero W 5 of 5. Its module's bytes differ from B2's, which my
prediction missed: pip's source builds embed a random build path, so they are
not byte for byte reproducible (`lab/emulation/results-1.18.md`). BuildKit changed to set it
for `linux/arm/v6` steps (B7, protocol 1.19) builds the unchanged Dockerfile
from source, and the image runs on the Zero W 5 of 5, where the same BuildKit
without the change (B6) installs B1's wheel. Its arm/v7 and amd64 builds are
unchanged, and a Dockerfile's own `QEMU_CPU` still wins
(`lab/emulation/results-1.19.md`).

#### 3.3.2 Go cross-compiled without `GOARM`

When Go cross-compiles for `arm` without `GOARM`, it defaults to ARMv7 [15].
No emulator is involved: the build runs at full speed on the build machine
and writes ARMv7 code into the arm/v6 image. Docker's own multi-platform
example passes `GOOS` and `GOARCH` from the target platform but not `GOARM`
(reported as docker/docs#26674), and 9 of the projects I contacted build in
exactly that way (notebook, 2026-11-18). Passing
`GOARM=${TARGETVARIANT#v}`, or `GOARM=6`, fixes it; go2rtc and the two Storj
projects in section 4 fixed it that way.

#### 3.3.3 A CPU check compiled out: libwebp

Runtime CPU checks can make a flagged library safe. libdav1d, the one library
tested this way, decodes AV1 bit-exactly on P2, P3, and P4 (T3, 60 of 60 on
P4), and a coverage trace shows none of its ARMv7-only instructions run under
P2 (T4); each trace covered only 20% to 24% of the library's code, so the rest
was not exercised. libwebp is the
exception. Its CMake build never defines `WEBP_HAVE_NEON_RTCD`, so on 32-bit
ARM it always reports NEON. On the Zero W, Raspberry Pi OS Trixie's own
`libwebp7` 1.5.0-0.1 is killed by SIGILL decoding lossy and lossless WebP, 10
of 10; Bookworm's 1.2.4 decodes, and so does the Trixie build with the check
forced off (T9, T10, `lab/webp/`). Upstream fixed the CMake build after my
report (section 4).

#### 3.3.4 Shared platform lists

Of the 73 repositories that crash in T7 and have a GitHub source, 39 build from a platform
list that at least 5 unrelated owners also use; the most common,
`linux/amd64,linux/arm/v6,linux/arm/v7,linux/arm64`, appears in the build files
of 37 owners (`lab/intent/t8-analysis.md`, exploratory).

### 3.4 RQ4: what the images claim (T12)

For 345 repositories (117 whose images crash in T7, a random 117 of the 332
flagged that do not, 111 clean controls) the README and Docker Hub text were coded for an ARMv6
claim on a 4-level rubric (`lab/claims/CODING.md`): 3 names ARMv6 hardware (a
Pi Zero or Pi 1, or "any" Raspberry Pi), 2 names the arm/v6 platform, 1 is
vague (Raspberry Pi or 32-bit ARM in general), and 0 is no claim. A separate
flag records whether the text disclaims ARMv6 (unsupported, untested, or known
to fail). Before discussion, coders A and B gave the same level to 37 of the
39 repositories in my random 40 that both could read (kappa 0.914; 0.946
weighted) and the same flag to 39 of 40 (`lab/claims/t12-agreement.md`). Four
repositories differed in some field: two on level, one on the flag, and one
both marked unreadable that coder A also gave a level. Each was settled by the
rubric's wording (`settled.csv`). In the three where coder A gave a usable
reading, the rubric matched it and I deferred; for the unreadable one, coder
A's level was dropped. The result with my readings is given below as a check.

| Group | Explicit claim (level 2 or 3) | No claim (level 0) |
|---|---|---|
| Crashes | 21 / 116, 18.1% (12.2 to 26.1) | 77.6% |
| Flagged, no crash | 36 / 112, 32.1% (24.2 to 41.3) | 58.9% |
| Clean controls | 27 / 101, 26.7% (19.1 to 36.1) | 61.4% |

Repositories whose images crash are less likely to claim ARMv6 support than
the other two groups together: −11.5 points (95% CI −20.2 to −1.6)
(`lab/claims/t12-analysis.md`); with coder B's readings, −12.4 (−21.2 to −2.5)
(notebook, 2026-11-19). Against each group alone the difference is −14.0
(−24.9 to −2.8) for flagged images that do not crash and −8.6 (−19.7 to +2.4)
for clean controls, so against clean images alone it is not clear. Most broken images promise nothing; the
platform is in the list, not in the documentation. T8's pre-registered rule
(any arm/v7 build counts as intent) gave 73 of 117 "intended", a rule a shared
list satisfies on its own. By T8's automatic keyword match on the Docker Hub
description and README, 18 of 117 (15%) name ARMv6 hardware or arm/v6; T12's two-coder
reading of the same repositories' Docker Hub descriptions and READMEs finds an explicit claim in 21 of 116.

**Users who asked for it** (exploratory: I read T8's issue matches for the 24
projects I contacted by hand; not a pre-registered test). One project shows
that the tag matters to real users. In January 2024 a NetAlertX user asked for
an ARMv6 image to run on Pi Zero W boards; the maintainer published one the
same day, and the user reported it running in production
(netalertx/NetAlertX#527). In May 2026 another user reported that the
container would not start on a Pi Zero W (netalertx/NetAlertX#1648). Over 31
comments the thread separated a capability error, which also appeared on
x86-64, from a segmentation fault in `python3 -m server` that the maintainer
could not reproduce on a Pi 4; the issue is still open, and the discussion
moved to netalertx/NetAlertX#1694, where I reported the cause (section 4). The segfault fits the
ARMv7 code in the image (32 compiled Python modules from `armv7l` wheels in
the tag I tested), but I did not reproduce that user's crash. For the other 23
projects I found no such report. That is not evidence of no users: a crash
without a clear error is easy to give up on, and Docker Hub does not count
pulls by architecture.

## 4. Disclosure

Before naming any image in this report, I reported 29 of the 34 images that
T11 had confirmed broken on the Zero W to their maintainers, in public on
their projects (24 contacts, 2026-11-18: 22 issues, a comment on an open
issue, and a discussion; `lab/outreach/sent.jsonl`), with the cause and a suggested fix, and said this
report would be published on 2026-12-18. By 2026-11-20, 7 had acted
(`lab/outreach/responses.md`): 5 fixed the build as suggested (go2rtc, two
Storj projects, nginx-ui, certbot_dns_duckdns) and 2 dropped arm/v6
(sabnzbd_exporter and vals-operator; vals-operator's release v0.13.0 no longer
has it). The fixed go2rtc,
nginx-ui, and certbot_dns_duckdns (v1.10.0) images were run on the Zero W and
no longer crash (no CPU fault, 5 of 5) (`lab/runs/2026-11-19-fixcheck-P4-*`,
`2026-11-23-fixcheck-P4-1`). The Storj fixes are not yet confirmed in a
published image, and I know of no release date. On 2026-11-28 two more closed their reports.
youtube-dl-server's owner fixed its build another way (pip runs under `QEMU_CPU=arm1176` on arm/v6,
plus a CI check for `armv7l` wheels), and the rebuilt image runs on the Zero W
and imports the formerly ARMv7 packages, 5 of 5 (`2026-11-28-fixcheck-P4-1`).
gonic had fixed its build as
suggested on 2026-11-26, and its `nightly` image runs on the Zero W, 5 of 5
(`2026-11-28-fixcheck-P4-2`; `latest` waits for its next release). On
2026-11-29 regclient and olareg fixed theirs (also setting `GOAMD64` from the
variant; olareg's fix waits for its next release, with no date I know of), and go2rtc's first release with the fix, v1.10.0, runs on the Zero W,
5 of 5 (`2026-11-29-fixcheck-P4-1`). regclient's release v0.12.0 (2026-12-03)
puts the fix in `regsync:latest`, which runs on the Zero W, 5 of 5
(`2026-12-13-fixcheck-P4-1`). On 2026-12-02 qd's maintainer fixed its
build another way (uv runs under `QEMU_CPU=arm1176` on arm/v6 and builds the
packages from source) and the next day asked for a board test of its `dev`
image before a release: on the Zero W it imports the formerly ARMv7 modules, 5 of 5
(`2026-12-03-fixcheck-P4-1`), and its web server starts in about 145 seconds
and answers requests, 5 of 5 (`2026-12-03-qdstart-P4-1`). Its release,
`20261206` (`latest`), passed the same checks on 2026-12-06, 5 of 5
(`2026-12-06-fixcheck-P4-1`, `2026-12-06-qdstart-P4-1`). On 2026-12-15
ownfoil's owner fixed its build the same way (pip under `QEMU_CPU=arm1176` on
arm/v6) and added a CI smoke test under that CPU model; the `develop-arm`
image runs on the Zero W and imports its compiled modules, 5 of 5
(`2026-12-15-fixcheck-P4-1`); its `latest` waits for the next release.
The libwebp finding went to upstream,
Raspberry Pi OS, and Debian (#1154426); upstream fixed CMake about 44 hours later
(129bfbabbeab, 2026-11-20; not yet in a release). Built with CMake inside
Raspberry Pi OS Trixie (from libwebp's source, without Debian's packaging),
the fixed libwebp decodes both files on the Zero W, 10 of 10,
where the commit before it is killed by SIGILL, 10 of 10, and it still uses
NEON on the Zero 2 W (T13, protocol 1.20, `lab/webp/results-1.20.md`). On
2026-12-08 another Zero W user wrote on the Raspberry Pi OS issue that they
had hit the same crash, and that libwebp built from source with autotools
does not crash. The
Go pattern went to Docker's documentation, where an outside contributor
opened the suggested change (docker/docs#26675, not merged); when a
maintainer of other affected projects asked about the amd64 equivalent, I
checked that `GOAMD64` needs the `v` (`${TARGETVARIANT}`, not
`${TARGETVARIANT#v}`, which builds silently as v1; `lab/outreach/goamd64-check/`),
and on 2026-12-12 the pull request was changed to it. The build-tool
cause went to BuildKit with the tested change (moby/buildkit#7447) and the
QEMU gap to binfmt (tonistiigi/binfmt#372), both on 2026-11-19. By 2026-12-15,
Raspberry Pi OS, BuildKit, and binfmt had not replied, Debian's maintainer had
asked how urgent the bug is (I answered on 2026-11-30), and 11 of the 24
maintainers had not acted.

On 2026-11-24, while answering a certbot collaborator's question, I found that
my suggested fix for certbot was wrong: its build installs with uv, not pip, so `PIP_NO_BINARY`
does nothing there. I then checked the posted fixes against the projects' own
build files (`lab/outreach/fix-audit-2026-11-24.md`; the four upstream reports
were not re-checked). Four of 39 were wrong
(certbot and qd install with uv; docker-crypto-miner's suggested
`ARM_TARGET=6` would build x86 code in the pinned xmrig; swarmpit's pinned
`docker:25.0.5` base is itself broken on arm/v6), and one was incomplete
(open-web-calendar, below). I corrected all four in public the same day: a
reply on certbot's discussion and edits, marked as edits, to the other three
issues, none of which had comments.

The extension (protocol 1.17), run after these contacts, confirmed 22 more
images broken on the Zero W. They had not been reported, which I found only in
a claim audit on 2026-11-23 (`docs/claim-audit.md`). On 2026-11-24 I reported
10 of them in 9 public issues, about 24 days before publication
(`lab/outreach/disclosure-ext-drafts.md`). Of the other 12, 5 were covered by
the first-round reports to the same maintainers (the same build and fix, or,
for one deprecated image, the same cause), 4 have
no public channel (an archived repository, issues turned off, or no public
source), 2 are in projects with no maintainer activity for over a year, and 1
no longer publishes arm/v6. python_in_bottle's owner fixed its build the same
day (UTC) as suggested; on the Zero W the rebuilt image runs, and imports both
formerly ARMv7 modules, 5 of 5 (`lab/runs/2026-11-24-fixcheck-P4-1`, `-P4-2`).
By 2026-11-29, four of the 9 projects had fixed their builds as suggested.
Both promhippie images, rebuilt the next day, run on the Zero W, 5 of 5
(`2026-11-25-fixcheck-P4-3`); wrtag's fix waits for its next release, which
is when it publishes images. On 2026-12-06 backrest fixed its build as
suggested (commit 791eba732652: arm/v6 keeps Alpine's rclone, built with
`GOARM=6`); its release v1.15.1 (2026-12-11) runs on the Zero W, and rclone,
which crashed before, now works, 5 of 5 (`2026-12-13-fixcheck-P4-1`).
open-web-calendar's owner asked for a pull
request; I built and tested the fix on the Zero W and the Zero 2 W (protocol
1.22, `lab/owc/results-1.22.md`; it also removes piwheels, whose glibc wheel
would have broken the next arm/v6 build) and opened it (niccokunzmann/open-web-calendar#1279,
not merged). A faucet maintainer answered that the ARMv7 module comes from an optional
dependency faucet does not use, so the faucet daemon never loads it; on the Zero W the daemon runs, and only
`fctl`, an internal testing script, is killed by SIGSEGV
(`2026-11-26-fixcheck-P4-1`), so it stays as is. tdl and swarmpit had not
replied.

The images are public, but a list of broken ones is new information, so this
report names no image I reported before its maintainers were told and given
30 days. Of the first 34, I did not report five: three (two of which, trilium-cn
and mediatracker, are named in 3.2.2) no longer publish linux/arm/v6 at their
current tag, and Boundary's repository is archived. The second round had about
24 days, and six images could not be, or were not, reported, and one no longer
needed it (above).
No maintainer was contacted without my explicit approval of the text. For
RQ4, other people's README and Docker Hub texts are not republished; the data
set holds only their URLs, SHA-256 hashes, and the codes (protocol 1.12 section 3).

## 5. Implications

- **Image maintainers:** QEMU's default CPU is ARMv7, so CI under it says
  nothing about arm/v6. Test under `QEMU_CPU=arm1176`, knowing its gaps
  (3.2.4); pass `GOARM=${TARGETVARIANT#v}` to Go; build Python packages from
  source for arm/v6 (B3) or on the device; or drop `linux/arm/v6` if no one
  tests it.
- **CI and tool providers:** one change in BuildKit, asking QEMU for an ARMv6
  CPU on arm/v6 steps, would stop pip from installing ARMv7 wheels for arm/v6 in every project
  that builds under QEMU in BuildKit and rebuilds with it (shown on one
  Dockerfile, 3.3.1; packages with no ARMv6 wheel then build from source,
  which needs the build tools); binfmt images ship QEMU without the CBZ and IT fix; examples
  of multi-platform builds should set the variant. None of this repairs images
  already published.
- **Distributions:** a runtime CPU check is part of the build, and a build
  system change can remove it silently (libwebp).

## 6. Threats to validity

- **Construct:** "statically broken" counts code that can run, not code that
  runs; 3.2.3 bounds the difference. T1 tests startup only, and T2 loads one
  file, so a clean result is not proof that the image works. The other way
  round, a flagged file that crashes when loaded may never be loaded in
  normal use: faucet's daemon runs (section 4). The scanner
  cannot see code emitted as data, and treats `mixed` and `unknown` files
  (11,963 runnable) as not broken. The claim rubric reads documentation, not
  intent.
- **Internal:** I wrote the scanner, the protocol, and the predictions, and I
  maintain ph-intercept, whose 1.5.4 release started the study (its `latest`
  is in the sample and scans clean); pre-registration and kept misses are the
  safeguards. Coder A is an AI model; coder B (me) checked 40 of its 345. P1
  and P2 use one QEMU version (8.2.2). Owner clustering (2.5).
- **External:** one ARMv6 board, one SD card, one OS build; the ARM1176's
  behavior in UNPREDICTABLE cases is that CPU's, not every ARMv6 CPU's. The
  sample is popular tags from three registries (2.1), frozen on
  2026-11-17, not all arm/v6 images; tags change after the freeze. T11 is a
  validation set, not a sample of the population. Mislabeled images (26 tags)
  are not tested under emulation. The images follow the OCI format, which
  Podman, containerd, and Kubernetes also run, so the findings should carry
  over, but I ran them only with Docker, and one board result (netalertx's
  file capabilities) depends on the runtime's settings; build tools other than BuildKit (for
  example Buildah) were not tested.
- The board and emulator benchmarks in the repository are context, not
  findings, and are not reported here.

## 7. Conclusion

About a third of popular arm/v6 tags carry ARMv7 code, and on a real Pi Zero W
an estimated one in eleven to one in four tags carries code that crashes when
it is loaded. Most of the tags that
crash get their ARMv7 code from Go's ARMv7 default when cross-compiling and from ARMv7
Python wheels, which pip installs under QEMU's default CPU. QEMU, the usual
safety net, hides both when it tests under its default CPU and is an imperfect
check under its ARMv6 model. The fixes are small, a build variable or a CPU
flag, and by 2026-11-20, two days after being told, 5 of the 24 maintainers had
fixed their builds and 2 had dropped arm/v6 (by 2026-12-15, 11 had fixed
them).

## Availability, funding, and competing interests

At publication, the code (MIT) and text (CC BY 4.0) go into the study's public
repository, and the code (MIT) and the text and data (CC BY 4.0), including the scan
results the analysis needs, into a Zenodo record (DOI added then). The study
had no outside funding: I paid for the hardware and the AI assistant myself.
I maintain ph-intercept, whose bug started the study (section 6); I have no
other competing interests.

## Acknowledgments

Code, runs, and drafts were produced with the AI assistant Claude (Anthropic),
as described in section 2.6.

## References

[1] M. Ugrin, "ph-intercept," GitHub repository. [Online]. Available:
https://github.com/m00grin/ph-intercept (accessed Nov. 17, 2026).

[2] M. Ugrin, "ph-intercept changelog: 1.5.5," GitHub. [Online]. Available:
https://github.com/m00grin/ph-intercept/blob/main/CHANGELOG.md (accessed Nov. 17,
2026).

[3] M. Ugrin, "Install markupsafe from source on linux/arm/v6," commit aec7f44,
GitHub. [Online]. Available: https://github.com/m00grin/ph-intercept/commit/aec7f44
(accessed Nov. 17, 2026).

[4] R. Shu, X. Gu, and W. Enck, "A study of security vulnerabilities on Docker
Hub," in *Proc. 7th ACM Conf. Data and Application Security and Privacy
(CODASPY)*, 2017, pp. 269-280, doi: 10.1145/3029806.3029832.

[5] N. Zhao, V. Tarasov, H. Albahar, A. Anwar, L. Rupprecht, D. Skourtis, A.
Warke, M. Mohamed, and A. Butt, "Large-scale analysis of the Docker Hub dataset,"
in *Proc. 2019 IEEE Int. Conf. Cluster Computing (CLUSTER)*, 2019, pp. 1-10, doi:
10.1109/CLUSTER.2019.8891000.

[6] C. Lin, S. Nadi, and H. Khazaei, "A large-scale data set and an empirical study
of Docker images hosted on Docker Hub," in *Proc. 2020 IEEE Int. Conf. Software
Maintenance and Evolution (ICSME)*, 2020, pp. 371-381, doi:
10.1109/ICSME46990.2020.00043.

[7] P. Gkikopoulos, V. Schiavoni, and J. Spillner, "Analysis and improvement of
heterogeneous hardware support in Docker images," in *Distributed Applications and
Interoperable Systems (DAIS 2021)*, Lecture Notes in Computer Science, Springer,
2021, pp. 125-142, doi: 10.1007/978-3-030-78198-9_9. Preprint: arXiv:2105.02606.

[8] T. Chung, "PEP 656: Platform tag for Linux distributions using musl," Python
Enhancement Proposals, 2021. [Online]. Available: https://peps.python.org/pep-0656/
(accessed Nov. 23, 2026).

[9] "Why does warehouse allow linux_armv6l and linux_armv7l wheels?," pypi/warehouse
issue 3668, GitHub, 2018. [Online]. Available:
https://github.com/pypi/warehouse/issues/3668 (accessed Nov. 23, 2026).

[10] piwheels, "FAQ." [Online]. Available: https://www.piwheels.org/faq.html
(accessed Nov. 23, 2026).

[11] "Docker buildx mulitarch armv6," Stack Overflow, question 66116587, 2021.
[Online]. Available: https://stackoverflow.com/questions/66116587 (accessed Nov.
23, 2026).

[12] "ARMv6 machine pulls v7 image from manifest list," moby/moby issue 37647,
GitHub, 2018. [Online]. Available: https://github.com/moby/moby/issues/37647
(accessed Nov. 23, 2026).

[13] ARM Ltd., *ARM Architecture Reference Manual*, ARM DDI 0100I, Jul. 2005,
secs. A6.8 and A7.1.17.

[14] P. Maydell, "target/arm: Make CBZ/CBNZ UNDEF before v6T2" and
"target/arm: Make IT insn undef when not present," QEMU commits c05e01a88581
and 50d6757147db, Aug. 2026; released in QEMU v11.0.5 and v11.1.2. [Online].
Available: https://github.com/qemu/qemu/commit/c05e01a885811f85c291ffa8513cb1d159b8c8b8
and https://github.com/qemu/qemu/commit/50d6757147dbc74b1b904535afaf986f72e942ae
(accessed Nov. 19, 2026).

[15] The Go Authors, "Command go: Environment variables," GOARM. [Online].
Available: https://pkg.go.dev/cmd/go (accessed Nov. 19, 2026).
