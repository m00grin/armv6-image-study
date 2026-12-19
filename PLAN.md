# Study plan (approved 2026-11-16)

Historical record: the plan as approved on 2026-11-16, last changed on
2026-11-17, kept as it was then. The protocol (`lab/PROTOCOL.md`) and the
report (`docs/report.md`, version 1.0.0, released 2026-12-18) supersede it,
and the notebook records every change. Some plans here changed: the report's
title is the research question, not the working title; the release is a
Zenodo record made by hand (doi 10.5281/zenodo.25404219), not through the
GitHub integration; the data files are named in the README; the report names
projects after disclosure, and images reported in the second round had about
24 days, not 30; and tiers 2 and 3 and the GitHub Action were not done. Of the
next steps in section 8, the board tests, the collection, the tier 1 scan,
and the report were done.

Working title: **Illegal Instruction: When arm/v6 Container Images Ship ARMv7 Code**
(chosen 2026-11-17; may change once results are in). Research question: how many
arm/v6 container images are quietly broken?

Author: Michael Ugrin ([ORCID 0009-0006-3909-9644](https://orcid.org/0009-0006-3909-9644)).
Plan date: 2026-11-16. Status: approved 2026-11-16. Pilot done ([results](docs/pilot.md)).

The study starts from a bug I found and fixed in my own project, ph-intercept
(1.5.4 shipped an ARMv7 MarkupSafe in its arm/v6 image; 1.5.5 fixed it). Prior
work is in [docs/related-work.md](docs/related-work.md).

## 1. Research question

Among widely used container images that publish a `linux/arm/v6` variant, how many ship
native code that needs an ARMv7 or newer CPU, and so would crash with "Illegal instruction"
on real ARMv6 hardware (Raspberry Pi Zero, Zero W, and Pi 1, all ARM1176JZF-S, ARMv6KZ with
VFPv2 and no NEON)?

Secondary questions:

- Where does the bad code come from: Python wheels, Node.js native addons, the base image
  itself, or other binaries?
- How often is the "arm/v6" image actually the arm/v7 image under another label (same
  manifest digest, or same layers)?
- For Python, which wheel tags (`manylinux_*_armv7l`, `musllinux_*_armv7l`) cause it?

## 2. What counts as "broken"

The scanner reads every ELF file in the image (executables and shared objects, including
`.so`, `.node`, and files with no extension) and classifies each 32-bit ARM ELF by its
`.ARM.attributes` section (the build attributes the compiler writes):

| Verdict | Rule |
|---|---|
| **incompatible** | `Tag_CPU_arch` is v6T2, v7, v8, or later. The compiler's baseline needs a newer CPU |
| **mixed** | ARMv6 baseline, plus code marked Thumb-2, NEON, or VFPv3+. This is code picked at run time after a CPU check. Reported, not counted as broken |
| **compatible** | `Tag_CPU_arch` is v6, v6K, v6KZ, or older, with nothing newer marked |
| **unknown** | No attributes section and no Go build info (old Go, stripped files, unusual toolchains). Reported separately, never counted as broken |
| **wrong-arch** | Not a 32-bit ARM ELF at all (for example aarch64 or x86) inside an arm/v6 image |

Change from the first draft: the draft counted Thumb-2, NEON, or VFPv3 alone as
incompatible. The pilot showed that Alpine's own musl loader is marked Thumb-2 on an
ARMv6KZ baseline, and Alpine runs on Pi Zeros, so those markers alone are now
"mixed".

An **image is "broken"** if its arm/v6 variant has at least one incompatible or wrong-arch
ELF file. To stay conservative the report also gives a stricter count: images where the
main entrypoint binary or its interpreter (for example `/usr/bin/python3`) is incompatible,
which means the container cannot start at all, versus images where only some module is
incompatible and fails only when it is imported or called (the ph-intercept 1.5.4 case).

Each incompatible file is tagged with its origin:

- **python-wheel**: under `site-packages/` or `dist-packages/`, with the wheel tag read from
  the matching `*.dist-info/WHEEL` file
- **node-addon**: `.node` files or under `node_modules/`
- **base-os**: files owned by the distro package database (`/lib`, `/usr/lib`, `/bin`, ...)
- **other**: anything else (app binaries, Go/Rust output, vendored libraries)

Note on ground truth: build attributes describe what the compiler targeted, not what
instructions actually appear. A file built with `-march=armv7-a` but using only ARMv6
instructions would be a false positive. The validation step (section 5) checks this.

## 3. Sampling

Goal: as many widely used images as possible, across several sources, focused on
current versions. The sample is frozen in the repo so anyone can rerun the exact
scan: `data/candidates.csv` lists every repository considered and where it came
from, and `data/sample.csv` lists each chosen tag with its digest and the freeze
date. The scanner reads images by digest, so later pushes do not change results.

**Step 1, candidates** (`armv6scan/candidates.py collect`):

| Source | Rule |
|---|---|
| Docker Official Images | All of them (181 on 2026-11-16) |
| Docker Hub search | Results sorted by pull count for about 150 queries covering languages, base images, Raspberry Pi, home automation, DNS, networking, media, monitoring, databases, CI, security, and more (list in the code) |
| Docker Hub namespaces | Every repository of any publisher that appears at least twice in search |
| Quay.io | Public repositories sorted by popularity |
| GitHub (GHCR and others) | Workflow files that mention `linux/arm/v6` (4,152 found by code search on 2026-11-16). For repositories with at least 50 stars that are not forks or archived, the image names are read from the workflow, plus the repository's own `ghcr.io/owner/name` |

All raw API responses are kept in `data/raw/` so the candidate list can be checked.

**Step 2, selection** (`armv6scan/candidates.py select`):

- Skip Docker Hub repositories with fewer than 100,000 pulls. GitHub-sourced images use
  the 50-star cutoff instead, since GHCR does not publish pull counts.
- For each remaining repository, choose up to three tags that publish
  `linux/arm/v6`: `latest`, the newest stable version tag, and the Alpine tag
  (`alpine` or the newest stable `-alpine`). The Alpine tag matters because many
  official images only build arm/v6 on Alpine. A digest that several tags share is
  scanned once.
- Results are reported per source, so the Docker Official Images part (a complete
  count of that group) is never mixed with the popularity-ranked part.

**Tiers.** The sample grows outward in tiers, each frozen and reported separately so
results stay comparable:

| Tier | Docker Hub | GitHub | Activity rule |
|---|---|---|---|
| 1 | 100,000+ pulls | 50+ stars | none (popularity is enough) |
| 2 | 10,000+ pulls | 10+ stars | pushed or tagged in the last 12 months |
| 3 | 1,000+ pulls | any stars | pushed or tagged in the last 12 months |

The activity rule keeps abandoned projects out, since nobody is left to fix them and
they would inflate the count. Each tier reuses the candidate lists already collected,
so widening costs scan time, not new searches.

**Step 3, history:** for images found broken, scan older release tags to find when
the problem started and whether it was ever fixed.

## 4. Method and limits

- **Read-only, anonymous registry access.** Anonymous pull tokens from Docker Hub and GHCR.
  The scanner only downloads manifests and layer blobs and reads them as tar streams in
  memory. Nothing is pulled into Docker, extracted to disk, or executed.
- **Docker Hub rate limits.** Anonymous manifest fetches are limited per IP (the scanner
  reads the `ratelimit-remaining` header and pauses before it runs out). Blob downloads
  do not count toward the limit but cost bandwidth. To keep the budget small:
  - cache every manifest and every per-layer result by digest (layers shared between
    images, such as base images, are scanned once)
  - skip arm/v6 layers whose digest matches an already-scanned arm/v7 layer and reuse
    the result
  - resume from cache after interruption
  - measured 2026-11-16: 100 anonymous manifest pulls per hour (`ratelimit-limit:
    100;w=3600`); HEAD requests are free, so tags are resolved with HEAD and cached
    manifests are reused
  - a Docker Hub login (my personal access token in a file only I can read, see
    `armv6scan/creds.py`) raises the pull limit and lets search page past 200 results;
    the scanner never prints, logs, or caches it
- **Bandwidth estimate:** most arm/v6 images are 5 to 300 MB compressed. 150 images
  is roughly 5 to 20 GB downloaded once, streamed, with nothing kept on disk except the
  JSON results.
- **Limits:** only the default tag is scanned in the primary sample; files without build
  attributes are "unknown"; images built for v6 but never meant for Pi Zero are still
  counted, since they advertise arm/v6.

## 5. Validation

1. **Known-bad vs known-good:** ph-intercept 1.5.4 (markupsafe armv7 wheel) must be flagged
   and 1.5.5 must be clean, on GHCR.
2. **Disassembly spot-check:** for a sample of flagged files, disassemble with
   `objdump` (reading only, not running) and confirm ARMv7-only instructions are present,
   such as `movw`/`movt`, `dmb`, or NEON instructions.
3. **Three-way comparison: default QEMU, QEMU as a Pi Zero, and the real Pi Zero W.**
   Every hardware test is also run twice under emulation on an x86 machine, in
   throwaway containers that are removed right after:
   - **Default QEMU**, the way CI builds and tests images. Expected: everything runs,
     which is why nobody notices.
   - **QEMU with `QEMU_CPU=arm1176`**, which emulates the Pi Zero's CPU. Expected: the
     same crashes as real hardware.
   - **Real Pi Zero W** (step 4), the ground truth.

   Any difference between QEMU-as-Pi-Zero and the real board is a finding by itself,
   since it shows whether `QEMU_CPU=arm1176` is a trustworthy CI check. That matters for
   the fix recommendations and for the GitHub Action.
4. **Real hardware: a Pi Zero W (arriving 2026-11-17).** Import each flagged module or run
   each flagged binary and record whether it dies with SIGILL. First targets: ph-intercept
   1.5.4 vs 1.5.5, certbot's `charset_normalizer`, and nginx:alpine's `libdav1d` (a
   likely false positive).

## 6. Deliverables

- **Code:** a new git repo here (`armv6-image-study`) with the scanner, a README,
  `LICENSE` (MIT for code), `CITATION.cff`, and tests built around the validation cases.
- **Dataset:** `data/results.csv` (one row per image) and `data/files.jsonl` (one row per
  flagged file), licensed CC BY 4.0. Code: MIT. Report and data: CC BY 4.0 (confirmed
  2026-11-17).
- **Report:** a short paper-style write-up (Markdown, built to PDF): question, method,
  results, limits, and how to fix it (`PIP_NO_BINARY`, building wheels on v6, or dropping
  arm/v6).
- **DOI:** publish the GitHub repo to Zenodo through its GitHub integration so each
  release gets a DOI, with my ORCID iD in `CITATION.cff` and `.zenodo.json`.

## 7. Responsible disclosure

- The report gives results in aggregate. Image names appear in the dataset because the
  images are public and the finding is reproducible, but the write-up does not single out
  maintainers.
- I decide on each maintainer contact case by case. Nothing is filed or
  sent automatically. Approach: send a short, friendly note with the fix. Maintainers
  get **30 days** after notice before the report names their image (decided
  2026-11-17; this is a compatibility bug, not a security issue).

## 8. Progress and next steps

Done 2026-11-16:

1. Plan approved.
2. Scanner written (standard library only, built-in ELF and ARM attribute parser).
3. Validated: ph-intercept 1.5.4 flagged (MarkupSafe armv7l wheel), 1.5.5 clean.
4. Pilot on 12 more images ([results](docs/pilot.md)): certbot shows the same bug.
5. Go support: the scanner reads `GOARM` from Go's embedded build info, so Go binaries
   get a real verdict. traefik and AdGuard Home are both `GOARM=6`.
6. Candidate collector and tag selector written and tested.

Next:

1. Pi Zero W tests (section 5, step 4).
2. Collect candidates with the Docker Hub login and freeze `data/sample.csv`.
3. Full scan of tier 1, then tiers 2 and 3.
4. The report.
5. A GitHub Action that runs the scanner in a project's CI, so maintainers can catch
   this before release.
