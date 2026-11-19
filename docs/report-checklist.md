# Report checklist (against docs/reporting-guides.md), 2026-11-18

For `docs/report-draft.md` as of commit 18bb64d. **Met**: the draft does it.
**Partial**: some of it is there, with what is missing. **Missing**: not there yet.
**N/A**: does not apply, with the reason.

## 0. A step skipped

- **Done 2026-11-19:** the three studies read (notes in `reporting-guides.md`
  section 2) and the second draft restructured from them. The tables below
  still describe the first draft; recheck them against the second.

- **Missing, and out of order:** `reporting-guides.md` section 2 says the three
  model studies (Shu et al. 2017, Zhao et al. 2019, Lin et al. 2020) are read
  for how they report sample, tooling, and threats "before the report is
  drafted". I wrote the first draft without that reading. It has to come
  before the second draft, and the draft's structure may change because of it.

## 1. ACM SIGSOFT General Standard

| Item | State | Where, or what is missing |
|---|---|---|
| Research question and motivation | Met | Section 1, four questions; the ph-intercept bug as motivation |
| Methodology named and appropriate | Partial | Methods are described but not named. Say what the study is: repository mining plus controlled experiments on emulation and hardware, plus a content analysis (T8, T12) |
| What, where, when, how data were collected | Partial | The how is there. Missing: the dates (candidate collection 2026-11-16 and 17, tier 1 freeze, T7, T11 and T6 run dates), registries and API limits, the mirror use |
| How data were analyzed | Partial | Kappa, Wilson, and Newcombe are used but not introduced in Methods; analysis-plan.md and the protocol should be cited there |
| Results answer the questions | Partial | RQ1 to RQ3 yes; RQ4 waits on T12 |
| Assumptions of statistical tests | **Missing** | Wilson and Newcombe assume independent units. Tags of one repository and repositories of one owner are not independent (the HashiCorp cluster in G1, re-pushed copies). Say so; the repository-level and re-push sensitivity rows partly answer it |
| Implications | Met | Section 5 (maintainers) |
| All major limitations | Partial | Section 4 has most. Add: owner clustering; frozen digests against today's tags (drift record); the candidate collection is not a random sample of all registries; one QEMU version (8.2.2) for P1 and P2; coder A is an AI model |
| Conclusions linked to evidence | **Missing** | No conclusion section yet |
| Risks and harms addressed | **Missing** | Naming projects with broken images (public data, but a public list); disclosure policy (no maintainer contacted without the owner's OK); libwebp disclosure timing; T12 coding other people's README text (kept out of the release, hashes only) |
| Visualizations not misleading | N/A for now | No figures yet. If added, the dataviz checks apply |

## 2. Repository Mining Standard

| Item | State | Where, or what is missing |
|---|---|---|
| Why mining fits the problem | Partial | Implied (what images contain). One sentence on why reading the images beats asking maintainers |
| Units of analysis | Partial | Tags and repositories are used; say which result uses which unit, and that T11 and T12 use images and repositories |
| Data sources and why | Partial | Docker Hub, GHCR, Quay are named; say why these three, and what was left out |
| Repository selection and its validation | Partial | Point to the candidate rules and the tier 1 freeze; describe the selection rules in the text |
| The selected repositories | Partial | `data/tier1-sample.csv` in the repo; the full results go to Zenodo (not yet) |
| Acquisition procedure | Partial | Registry API by digest, rate limits, `mirror.gcr.io` fallback (T11), multi-member gzip fix: add a paragraph |
| Sampling strategy | Partial | Tier 1 rules; T11's stratified draw (seed 20261118); T12's sample (seed 20261119): describe each where used |
| Dataset characteristics | **Missing** | Registry split, pull counts, base distributions, image ages, sizes: one table |
| Preprocessing | Partial | Enrichment (runnable files only, firmware, wrong-arch classes), the gzip audit: summarize |
| Measures and their validity | Partial | The scanner's verdict is the measure; its validity is T7 and T11. Also cite the scanner's tests (30 at the time, 40 tests in the suite now) and the ph-intercept check |
| Threats to external validity | Partial | One board and OS build; registries and dates; arm/v6 tags that are popular enough to be collected |

## 3. Benchmarking Standard

- **N/A or to decide:** the draft does not use the benchmarks (bench runs on
  P1 to P4). Either drop them from the report and say they are context in the
  repository only, or add a short context section, with setup and repetitions
  as the standard asks.

## 4. AI use (docs/ai-use.md; COPE, ACM, IEEE)

- **Partial:** the draft points to `docs/ai-use.md` from Limits. Missing: a
  Methods paragraph saying which assistant and model did what, what I did, the
  safeguards, and the errors they caught (several are in the notebook); that
  coder A is a Claude model; and an acknowledgment line (IEEE).

## 5. References

- **Partial:** `related-work.md` is IEEE style with DOIs. The draft's R1 and R2
  need full IEEE form (R1: Arm document number and year; R2: QEMU repository
  URL and access date) and merging into one numbered list. Every link is
  rechecked before publishing (report-plan.md section 1).

## 6. Numbers to recheck when the draft is final

- Every number in the draft has a record named next to it. Before
  publishing, regenerate each generated table (`analysis/out`,
  `lab/validation/t11-analysis.md`, `lab/sweep/secondary-1.14.md`,
  `lab/build/t6-results-1.15.md`, `lab/intent/t8-analysis.md`) from a clean
  checkout and diff them against the committed ones.
