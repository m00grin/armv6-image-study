# Release plan (updated 2026-12-17)

Nothing has been pushed or uploaded. This lists what the first release would
hold, and the decisions that are the study owner's to make first.

## 1. Decisions needed

1. **Disclosure before naming images:** decided and done. 29 of the 34 images
   confirmed broken on the Zero W were reported to their maintainers on
   2026-11-18 (24 contacts, `lab/outreach/sent.jsonl`; the other 5 no longer
   publish arm/v6 at their current tag, or Boundary's repository is archived);
   the report may name them from 2026-12-18.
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
   hook is not used, since it would make a second, software-only record, so
   the repository has no `.zenodo.json` (removed 2026-12-17); the record's
   fields are set by hand.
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

## 3. Release day runbook (2026-12-18 UTC)

Each step that changes something public waits for the study owner's yes.

1. **Last sweep and rescan.** Check every thread in `responses.md` for replies.
   Rescan all reported images (the 24 first-round contacts and the 9
   second-round projects) at their current tags, read-only, and bring report
   section 4, `responses.md`, `docs/summary.md`, and the README status up to
   this date.
2. **Final text.** Take "(second draft)" and the draft status lines off the
   report and the summary, and set the README status to "Released".
3. **Reserve the DOI (owner, on zenodo.org).** New upload, then "Get a DOI
   now!". Do not publish yet, and do not delete the draft: deleting it loses
   the DOI.
4. **Put the DOI in the repository.** `CITATION.cff`: `version: 1.0.0`,
   `date-released: 2026-12-18`, `doi:`, an abstract with the findings, and a
   `preferred-citation` of type `report`. README "Citing": the citation line and
   the DOI link. Report "Availability": the DOI.
5. **Checks on the final commit.** `tools/privacy-check.sh`, the history scan
   (patterns over `git log --all -p` and the commit emails), the clean-clone
   regeneration (`docs/claim-audit.md` section 1), and the tests.
6. **Commit and tag.** An annotated tag `v1.0.0` on that commit.
7. **PDFs from the tag**, with `lab/tools/make-pdf.py --doi <DOI>` (no
   `--private`), in the pinned container. Read the title pages.
8. **Zenodo files**, each listed with its SHA-256 in `SHA256SUMS`:
   - `armv6-image-study-v1.0.0.zip` (`git archive v1.0.0`)
   - `armv6-study-report.pdf`, `armv6-study-summary.pdf`
   - `results-and-manifests.tar.gz` (`results/`, `cache/manifests/`)
   - `raw-api-responses.tar.gz` (`data/raw/`, after the privacy review in
     `lab/privacy-review-2026-11-18.md` is repeated on it)
   - `lab-images.tar` (`lab/tools/images/*.tar.gz`, 2.2 GB)
   - `cache/claims/key.json`
   - Not uploaded: the fetched README and Docker Hub texts and coder A's
     transcript, which quotes them (other people's text; their hashes and URLs
     are published).
9. **GitHub (owner's yes).** Create `m00grin/armv6-image-study` as a public
   repository, push `main` and the tag, add a description and topics, and
   make a release `v1.0.0` with the two PDFs and the DOI in its notes. Leave
   Zenodo's GitHub integration off, so it does not make a second record.
10. **Publish on Zenodo (owner).** Resource type Publication, Report. Creator
    with ORCID. Licenses: CC BY 4.0 and MIT, with the description saying which
    covers what. Version 1.0.0, publication date 2026-12-18. Related work: the
    GitHub repository ("is supplemented by"). Preview, then publish.
11. **After.** The DOI resolves and the GitHub "Cite this repository" box shows
    the citation. Add the record to the ORCID profile. Remove the workstation
    package holds (notebook 2026-11-17 02:38) and record it.

## 4. Optional, each needs an OK

- Clear the Zero W's build cache from T6 (143.5 MB).
