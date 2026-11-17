# Analysis plan

Written 2026-11-17, while the tier 1 scan was still running (946 of 1,714
tags scanned at 07:26 UTC), and committed before it finished. Category totals were counted
once, only to size problems with the scanner's rules
([gap review](../lab/proposals/gaps-2026-11-17.md)); no result was computed or
compared. Any change to this plan after the scan finishes is listed at the end
with its date and reason, and the report shows both the planned and the changed
analysis.

## 1. Units and denominators

- **Unit:** one tag in the frozen sample (`data/tier1-sample.csv`), resolved to its
  `linux/arm/v6` manifest digest at freeze time. Tags that share a digest were
  already merged when the sample was frozen.
- **Denominator:** tags whose scan ended with an arm/v6 image read completely.
  Excluded, and counted in a table of exclusions: `error` (scan failed),
  `no-armv6` (the frozen digest no longer has an arm/v6 entry), and
  `single-platform` (not a multi-platform index).
- **Repository level:** a repository counts as broken if any of its sampled tags
  is broken. Reported alongside the tag level, never instead of it.
- Tiers are reported separately and never pooled. Within tier 1, the Docker
  Official Images (a complete census of that group) are reported apart from the
  popularity-ranked rest, and GitHub-sourced images apart from Docker Hub ones.

## 2. Primary outcome

**Share of arm/v6 tags that are statically broken:** at least one ELF file with an
`incompatible` verdict, or the image is mislabeled (section 4). With a 95% Wilson
score interval.

Reported in three nested levels, from strictest to widest:
1. **broken at start:** the entrypoint, its interpreter, or the dynamic loader is
   incompatible (scanner rule), plus images that crash at start in the emulated
   startup test (when that test has been run; reported as a separate column, so
   the static and the tested numbers stay apart)
2. **broken on use:** an incompatible file the entrypoint does not obviously need
3. **any incompatible file**

## 3. Secondary outcomes

- Bad files by origin: python-wheel, node-addon, system (split by base
  distribution, from `/etc/os-release`), other, Go.
- Unique causes: distinct flagged files by SHA-256, and distinct
  (package, version) pairs for wheels and distribution packages. Reported next to
  the per-tag counts, so one broken wheel in 30 images reads as one cause.
- For Python wheels: the wheel tags (`manylinux_*_armv7l`, `musllinux_*_armv7l`,
  others).
- Share of tags whose arm/v6 manifest digest equals the arm/v7 one.
- `mixed` and `unknown` files: counted and reported, never added to "broken".

## 4. Rules fixed now

- **wrong-arch.** An image counts as **mislabeled** (broken) when its entrypoint
  is wrong-arch, or when wrong-arch files outnumber 32-bit ARM ones. Wrong-arch
  files in any other image are **bundled foreign files**: reported, not counted
  as broken. This changes the plan's original rule (any wrong-arch file means
  broken). The change was made from the size of the category, before any result
  was computed.
- **Runtime dispatch.** A file stays `incompatible` by its build tag even when
  hardware tests show it runs (libdav1d). The report adds a validated correction
  (section 5) instead of reclassifying files by hand.

## 5. Validation and correction

- From the validation set run on P2 and P4 (gap review item D2): the positive
  predictive value (flagged files that crash on P4 when their code runs) and the
  negative predictive value (unflagged files that run), each with a Wilson
  interval.
- QEMU against hardware: a 2x2 table of P2 outcome against P4 outcome on the same
  runs, with agreement and Cohen's kappa.
- The corrected estimate (static share times PPV, plus the missed share from the
  NPV) is reported as a secondary result, clearly labeled as model-based, next to
  the static share. It is not computed if the validation set has fewer than 30
  files on either side.

## 6. Sensitivity checks

- Tag level against repository level.
- Removing re-pushed copies: tags whose arm/v6 layer digests all appear in
  another sampled tag from a different namespace.
- Recently updated only: tags pushed in the last 12 months (from
  `tag_last_updated`).
- Without the GitHub-sourced images.

## 7. What is not claimed

- Pull counts are lifetime totals across all architectures; nothing here
  estimates how many Pi Zeros run these images.
- `ok` on hardware means the tested code path did not trap, not that the file is
  ARMv6-clean.

## Changes since this plan was committed

- **2026-11-17, before the scan finished: only runnable files count.** Testing the
  section 4 rule on 4 images showed that `golang:alpine` came out "mislabeled",
  because the Go toolchain ships relocatable object files (`.syso`) for many
  architectures, and they outnumbered its ARM files. Object files are linker
  inputs and never run. So both rules in section 4, and the "any incompatible
  file" count in section 2, now use only ELF files of type `exec` or `dyn`; other
  ELF types are reported, not counted. Implemented in `armv6scan/enrich.py`,
  with tests in `tests/test_enrich.py`. No result had been computed when this
  changed; the test runs only checked the rule's output on single images.
- **2026-11-17, before the scan finished: firmware for other processors.** The
  scan of Raspberry Pi OS (gap review A8) found 38 "wrong-arch" and 2
  "incompatible" files that are all firmware for other chips (Wi-Fi chips,
  VideoCore, a MediaTek Cortex-M coprocessor) under `/usr/lib/firmware` and
  `/usr/lib/raspi-firmware`. The main CPU never runs them. Files under a
  directory named `firmware` are now reported separately and never counted as
  broken or as mislabeling evidence.
- **2026-11-17, after the scan, while writing the analysis script: re-pushed
  copies (section 6).** Read literally ("tags whose arm/v6 layer digests all
  appear in another sampled tag from a different namespace"), the rule removes
  every image whose layers are a subset of another's. That removes base images
  such as `alpine` (every Alpine-based image contains its layers) and both tags
  of a copied pair. Implemented instead as: tags with an identical arm/v6 layer
  set in different namespaces are copies, and the most-pulled one is kept. I
  decided this after seeing the first output of the literal-equality version
  (which removed both copies of each pair). Both gave a broken share of 31.8%;
  the report gives the rule as implemented.
