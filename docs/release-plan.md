# Release plan (draft, 2026-11-18)

Nothing has been pushed or uploaded. This lists what the first release would
hold, and the decisions that are the study owner's to make first.

## 1. Decisions needed

1. **Disclosure before naming images.** The README promises: "Maintainers of
   affected images are contacted privately with a suggested fix before the
   report names any image." The report draft names images (netalertx-dev,
   trilium-cn, mediatracker, certbot, and the C1 to C5 controls). The options:
   (a) contact those maintainers first and wait a fixed time, (b) publish
   aggregate results and refer to images by anonymous ID, with the mapping held
   back until disclosure, or (c) change the README's promise before
   publishing. The dataset itself (scan results per tag) names every image
   either way. That is public data, but it is a public list.
2. **The "confirmed on a real Pi Zero W" line** in the README's Limits says
   flagged files are confirmed "before any result is published". T11 confirmed
   a validation set of 66 images, not every flagged file. That sentence should
   say so.
3. **libwebp report:** send it (draft in `lab/outreach/`), and when relative to
   the release.
4. **Data license:** the README already says CC BY 4.0 for `data/` and
   `docs/`; extend it to `results/` and `lab/` records, or not.
5. **One Zenodo record or two:** software (scanner, harness) and dataset
   (results, raw API responses, run records) together, or as two linked
   records.
6. **GitHub repository:** public at release, or the Zenodo archive only.

## 2. What goes where

| Item | Size | Git (public repo) | Zenodo |
|---|---|---|---|
| Scanner `armv6scan/`, `scan.py`, `tests/` | small | yes | yes (git archive) |
| Harness and tools `lab/harness/`, `lab/tools/`, `analysis/` | small | yes | yes |
| Protocol, proposals, notebook, run records `lab/` | 1 to 2 MB per run set | yes | yes |
| Docs and report `docs/` | small | yes | yes |
| Scan results `results/` (tier 1, enriched) | 31 MB | no (ignored) | yes |
| Raw API responses `data/raw/` | 179 MB | no (ignored) | yes, after the review in `lab/privacy-review-2026-11-18.md` is repeated on the final files |
| Saved lab images `lab/tools/images/*.tar.gz` | a few hundred MB | no | yes, with their SHA-256 (they rebuild from the committed Dockerfiles, but the bytes prove what ran) |
| Fetched README and Docker Hub texts `cache/claims/texts/` | small | **no** | **no**: other people's text; only hashes and URLs are published (protocol 1.12 section 3) |
| Coder A's folder and transcript | small | codes yes, after T12 | codes yes; transcript: decide (it holds the fetched texts' snippets) |
| T12 group key `cache/claims/key.json` | small | after both coders finish (its hash is already committed) | yes |

## 3. Before tagging the release

- T12 finished: coder B, the comparison, settled codes, `claims-analyze.py`
  run, and the report section written.
- Second report draft after reading the three model studies
  (`docs/report-checklist.md` section 0), then every Missing item in the
  checklist closed or explained.
- Every generated table regenerated from a clean checkout and diffed.
- The privacy scan repeated on the final commit and the final Zenodo files.
- `CITATION.cff`: version 1.0.0, `type: software` plus a dataset reference (or
  two records), abstract updated with the findings, date of release.
- `.zenodo.json`: description, related identifiers (GitHub, the report), the
  data license.
- Remove the workstation package holds (notebook 2026-11-17 02:38) and record
  it.
- A git tag for the exact commit the report cites.

## 4. Optional, each needs an OK

- Re-run the 1.14 probes under QEMU v11.1.2 or later to confirm the upstream fix
  (needs a second QEMU build on the workstation, or a VM).
- Clear the Zero W's build cache from T6 (143.5 MB).
