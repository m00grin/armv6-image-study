# Release plan (draft, updated 2026-11-23)

Nothing has been pushed or uploaded. This lists what the first release would
hold, and the decisions that are the study owner's to make first.

## 1. Decisions needed

1. **Disclosure before naming images:** decided and done. All 34 images
   confirmed broken on the Zero W were reported to their maintainers on
   2026-11-18 (24 contacts, `lab/outreach/sent.jsonl`); the report may name
   them from 2026-12-18.
2. **README Limits line on hardware confirmation:** corrected 2026-11-19 (a
   validation set, not every flagged file).
3. **libwebp report:** sent 2026-11-19 (upstream 587464232, Raspberry Pi
   trixie-feedback#122, Debian #1154426).
4. **Data license:** decided 2026-11-19: code MIT; everything else
   (`data/`, `docs/`, `results/`, `lab/` records) CC BY 4.0. Set in the
   README and `CITATION.cff`; the Zenodo record lists both.
5. **One Zenodo record or two:** decided 2026-11-19: one record for the
   whole study (code, data, report), uploaded by hand, with the GitHub
   repository as a related identifier. Zenodo's automatic GitHub release
   hook is not used, since it would make a second, software-only record.
6. **GitHub repository:** decided 2026-11-19: public at release.

## 2. What goes where

| Item | Size | Git (public repo) | Zenodo |
|---|---|---|---|
| Scanner `armv6scan/`, `scan.py`, `tests/` | small | yes | yes (git archive) |
| Harness and tools `lab/harness/`, `lab/tools/`, `analysis/` | small | yes | yes |
| Protocol, proposals, notebook, run records `lab/` | 1 to 2 MB per run set | yes | yes |
| Docs, report, and plain-language summary `docs/` | small | yes | yes |
| Scan results `results/` (tier 1, enriched) | 31 MB | no (ignored) | yes |
| Image manifests `cache/manifests/` (needed by `analysis/analyze.py`'s re-push check; it stops without them) | 12 MB | no (ignored) | yes |
| Raw API responses `data/raw/` | 179 MB | no (ignored) | yes, after the review in `lab/privacy-review-2026-11-18.md` is repeated on the final files |
| Saved lab images `lab/tools/images/*.tar.gz` | a few hundred MB | no | yes, with their SHA-256 (they rebuild from the committed Dockerfiles, but the bytes prove what ran) |
| Fetched README and Docker Hub texts `cache/claims/texts/` | small | **no** | **no**: other people's text; only hashes and URLs are published (protocol 1.12 section 3) |
| Coder A's folder and transcript | small | codes yes, after T12 | codes yes; transcript: decide (it holds the fetched texts' snippets) |
| T12 group key `cache/claims/key.json` | small | after both coders finish (its hash is already committed) | yes |

## 3. Before tagging the release

- Done 2026-11-19: T12 finished (coder B, the comparison, settled codes,
  `claims-analyze.py` run, the report section written); the second report
  draft after reading the three model studies, with the checklist's items
  closed or explained.
- Rescan all 24 reported images on 2026-12-18 and bring report section 4,
  `lab/outreach/responses.md`, and the plain-language summary
  (`docs/summary.md`) up to that date; take "(second draft)" off the title.
- Every generated table regenerated from a clean checkout and diffed.
- The privacy scan repeated on the final commit and the final Zenodo files.
- `CITATION.cff`: version 1.0.0, `type: software` plus a dataset reference (or
  two records), abstract updated with the findings, date of release.
- `.zenodo.json`: description, related identifiers (GitHub, the report), the
  data license.
- Remove the workstation package holds (notebook 2026-11-17 02:38) and record
  it.
- A git tag for the exact commit the report cites.
- PDFs of the report and the summary for the Zenodo record, from the tagged
  commit with `lab/tools/make-pdf.py` (container `lab/tools/Dockerfile.pdf`,
  pinned), without `--private`; the title page then gets the DOI.

## 4. Optional, each needs an OK

- Done 2026-11-19 in protocol 1.18 (E3): the 1.14 probes under QEMU v11.1.2,
  built in a container; it traps CBZ and IT as the Zero W does.
- Clear the Zero W's build cache from T6 (143.5 MB).
