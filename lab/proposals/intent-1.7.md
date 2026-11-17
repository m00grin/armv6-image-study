# Proposal for protocol 1.7: was arm/v6 support intended? (T8)

**Status: approved 2026-11-17 as protocol 1.7** (approval in chat: "Approve
1.7"). Written and committed (b653a0b) while T7 was still running, before any of
the measurements below were taken and before T7's results were joined to
anything.

## 1. Why

T7 is finding images whose arm/v6 build crashes on an emulated ARM1176 and not on
QEMU's default CPU. Whether that matters depends on who the arm/v6 build is for.
The question here is not "how many people run this on a Pi Zero" (no registry
publishes pulls per platform, so I cannot measure it), but: **did the publisher
intend to support ARMv6 hardware, or did arm/v6 come along by accident?** A
crash in an image that promises Pi Zero support fails the people it was made
for. A crash in an image whose platform list was copied from somewhere fails
nobody the maintainer had in mind, and the fix may be to drop the platform.

## 2. Background, checked before writing this

- **Which hardware needs arm/v6.** ARM11 (ARMv6) devices: Raspberry Pi Zero and
  Zero W, Raspberry Pi 1 (A, B, A+, B+), and Compute Module 1. Every later Pi is
  ARMv7 or ARMv8.
- **Why a broken arm/v6 image goes unnoticed.** containerd picks images by
  platform with a fallback chain for arm: a host that wants arm/v8 also accepts
  arm/v7, arm/v6, and arm/v5, and arm/v7 accepts arm/v6 and arm/v5; when several
  match, the newest variant wins. Source: `compare.go` in
  github.com/containerd/platforms, commit 848e0109dc3e6d79bdcc7c5829f891c87d756643
  (2026-11-09), functions `archMatch` and `numberedVariantMatch` (floor "v5" for
  arm). The workstation runs Docker Engine 29.10.0 with containerd v2.4.2. So an
  arm/v6 build that contains ARMv7 code is used without trouble by every 32-bit
  ARMv7 host when the image has no arm/v7 build, and only ARMv6 hardware crashes.
  This is checked once in practice (I0) rather than taken from the source alone.

## 3. Measurements (T8)

Unit: the repository (one row per repository in the T7 list), except I1, which
is per tag. All sources are public and read-only. Nothing is sent to anyone, no
issue is opened, and no maintainer is contacted.

- **I0, fallback check.** On the workstation, resolve one T7 image whose index
  has arm/v6 and no arm/v7 with `--platform linux/arm/v7`, and record which
  manifest digest Docker picks. Expected: the arm/v6 one. One pull, from
  mirror.gcr.io when available.
- **I1, does a v7 build exist?** From each tag's index manifest (already in the
  scan cache; no new pulls): whether it lists linux/arm/v7, linux/arm64, both, or
  neither, next to linux/arm/v6. With an arm/v7 sibling, the arm/v6 build only
  ever serves ARMv6 hosts (and hosts that ask for v6), so its users are exactly
  the people who crash.
- **I2, documented support.** The repository's description from Docker Hub
  (`hub.docker.com/v2/repositories/<namespace>/<name>/`, which does not count
  toward pulls), and the README of the source repository when the image's config
  has an `org.opencontainers.image.source` label pointing to GitHub. Matched,
  case-insensitively, against a fixed list written here:
  - ARMv6 device: `pi zero`, `zero w`, `zero 2`, `pi 1`, `raspberry pi 1`,
    `model b+`, `pi model b`, `compute module 1`, `armv6`, `arm/v6`, `armel`,
    `arm11`, `bcm2835`
  - Raspberry Pi in general: `raspberry`, `rpi`, `raspbian`
  - Classes: **v6 named** (an ARMv6 device term other than `zero 2`, which is
    ARMv7/ARMv8 and is recorded but counts as Pi in general), **Pi named**,
    **none**, **no description**. `armel` is ARMv5-class in Debian; it is kept
    because projects use it loosely, and every match records the matching text so
    the count can be redone without it.
- **I3, where the platform list comes from.** In the source repository (as I2):
  every file under `.github/workflows/`, plus `docker-bake.hcl`, `Makefile`, and
  `.goreleaser.y*ml` at the top level, searched for `linux/arm/v6` and `arm/v6`.
  Classes: **explicit** (the string appears in a build file), **indirect** (no
  explicit string, but a build file uses a variable or a reusable workflow for
  platforms), **not found**, **no source** (no GitHub source label). For
  explicit lists, record the whole list, to count how often the same list
  appears across unrelated repositories.
- **I4, have users hit it?** GitHub issue search (`gh api search/issues`) in the
  source repository for `"illegal instruction"`, `"pi zero"`, `armv6`, and
  `"exec format error"`. Record count, numbers, state (open or closed), and
  dates. I do not read intent into a closing; I record its state only.

## 4. Analysis

- Rows: every repository in `lab/sweep/t7-images.csv`. The collection script
  writes I1 to I4 without T7 outcomes in the same file; the join to T7 happens
  only after collection is complete, so the classification cannot be steered by
  knowing which images crash.
- Groups, from T7's final records: **crashes** (P2 SIGILL in all 5 runs, and no
  SIGILL on P1), **flagged, no crash**, and **clean controls**. Counts with
  Wilson 95% intervals, as in `docs/analysis-plan.md`.
- Decision rule for each crashing repository, fixed now:
  - **intended**: I2 is "v6 named", or I1 shows an arm/v7 sibling. The arm/v6
    build exists for ARMv6 hardware and fails it.
  - **incidental**: I2 is "none" or "no description", I1 shows no arm/v7
    sibling, and I3 is "explicit" with a list that also appears in at least 5
    unrelated repositories. Likely a copied list; the arm/v6 build is mostly used
    as a fallback by ARMv7 hosts.
  - **unclear**: everything else.
- Pi-in-general mentions are reported but do not decide the class, since most
  such projects mean a Pi 3 or 4.
- I4 is reported for every group: issue reports in clean controls give the
  background rate of these words.

## 5. Order and limits

- Starts after T7 finishes and its timeouts are rerun. The collection script is
  committed before it runs.
- GitHub API calls stay under the documented rate limits, with a pause on a 403
  or 429. Docker Hub description reads are spaced at least 1 s apart.
- Limits to report: a description can be out of date; a source label can be
  missing or wrong; projects can discuss a crash elsewhere (forums, Discord)
  where I do not look; and "intended" is a reading of public text, not the
  maintainer's own answer.
