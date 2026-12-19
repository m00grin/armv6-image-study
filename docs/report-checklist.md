# Report checklist (against docs/reporting-guides.md), 2026-11-19

Written for the second draft of `docs/report.md`; updated 2026-12-19 for
version 1.0.0, released 2026-12-18. **Met**: the report does it.
**Partial**: what is missing. **N/A**: with the reason. The model studies were
read first (notes in `reporting-guides.md` section 2).

## 1. ACM SIGSOFT General Standard

| Item | State | Where |
|---|---|---|
| Research question and motivation | Met | 1 |
| Methodology named and appropriate | Met | 2, first paragraph |
| What, where, when, how data were collected | Met | 2.1 (steps, dates, counts, exclusions), 2.4 |
| How data were analyzed | Met | 2.5; protocol and analysis plan cited |
| Results answer the questions | Met | 3.1 to 3.4, one per RQ |
| Assumptions of statistical tests | Met | 2.5 (independence; sensitivity rows) |
| Implications | Met | 5, per audience |
| All major limitations | Met | 6 |
| Conclusions linked to evidence | Met | 7 |
| Risks and harms addressed | Met | 4, last paragraph |
| Visualizations not misleading | N/A | no figures |

## 2. Repository Mining Standard

| Item | State | Where |
|---|---|---|
| Why mining fits | Met | 2, first paragraph |
| Units of analysis | Met | 2.3, last paragraph |
| Data sources and why | Met | 2.1, first paragraph |
| Selection and its validation | Met | 2.1 table; known-answer check (ph-intercept) |
| The selected repositories | Met | `data/tier1-sample.csv` is in the repo; full results are in the Zenodo record (doi 10.5281/zenodo.25404219) |
| Acquisition procedure | Met | 2.1 (registry API, pull limit, mirror, gzip audit) |
| Sampling strategy | Met | 2.1 (tier 1); T7, T11, 1.17, T12 draws named where used, seeds in their records |
| Dataset characteristics | Met | 2.2 |
| Preprocessing | Met | 2.3 (runnable files, foreign files) |
| Measures and their validity | Met | 2.3; validity in 3.2 |
| Threats to external validity | Met | 6 |

## 3. Benchmarking Standard

- **N/A:** the benchmarks are context only and not reported (6, last item).

## 4. AI use (docs/ai-use.md; COPE, ACM, IEEE)

- **Met:** methods paragraph 2.6 (tool, model, roles, coder A), and an
  acknowledgment line.

## 5. References

- **Met:** one IEEE list, [1] to [15], each cited in the text; every link and
  DOI resolves (checked 2026-12-19; ACM's and Stack Overflow's sites refuse
  scripted requests, so ACM's DOI redirect and Stack Overflow's API were
  checked instead).

## 6. Before publishing (done)

- Regenerate every generated table (`analysis/out`, `lab/validation/`,
  `lab/sweep/secondary-1.14.md`, `lab/build/t6-results-1.15.md` (`t6-analyze.py`),
  `lab/intent/t8-analysis.md`, `lab/claims/t12-analysis.md`) from a clean
  checkout and diff them against the committed ones. Done 2026-11-19, and
  again 2026-12-19 from a clean clone of 239fe6e (the release commit,
  176d043, changes only `README.md` and `lab/NOTEBOOK.md` after it): every
  output identical, 40 of 40 tests pass.
- `lab/emulation/results-1.18.md` and `results-1.19.md` are written by hand
  from their run records (small tables, no script); check each cell against
  the records. Done 2026-12-19: every cell matches. One detail is not in a
  record: that the 1.19 unit test (row U) ran offline rests on the method in
  `lab/proposals/buildkit-1.19.md`; the log has the Go version and the results.
- Update section 4 with responses up to the release date, including
  moby/buildkit#7447 and tonistiigi/binfmt#372. Done 2026-12-18 (notebook).
