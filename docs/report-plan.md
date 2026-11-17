# Report plan

Written 2026-11-17, after T7, T9, and T10 (emulation) and before any Zero W run.
It maps each part of the report to the records it will rest on, and lists what is
still missing. The structure follows the guides in [reporting-guides.md](reporting-guides.md)
(ACM SIGSOFT Empirical Standards: General, Repository Mining, Benchmarking). The
analysis itself follows [analysis-plan.md](analysis-plan.md),
committed before the tier 1 scan finished; nothing here changes it.

## 1. Outline and evidence

| Section | Claim or content | Evidence (in the repo) | State |
|---|---|---|---|
| Introduction | The ph-intercept 1.5.4 MarkupSafe bug; why arm/v6 images can carry ARMv7 code; why CI does not notice (QEMU's default CPU is ARMv7; Docker's arm fallback chain) | `PLAN.md`; NOTEBOOK 00:05 `uname -m` table; proposals/intent-1.7.md section 2 (containerd source) | ready |
| Related work | Prior studies and reports | `docs/related-work.md` (checked source by source 02:36) | ready; recheck links before publishing |
| Method: sample | Candidate collection, selection, tier 1 freeze (1,714 tags, 1,402 repositories) | `data/candidates*.csv`, `data/tier1-sample.csv`, NOTEBOOK 01:20 to 03:01 | ready |
| Method: scanner | Verdict rules, enrichment rules (runnable only, firmware, wrong-arch classes), validation on ph-intercept | `armv6scan/`, `tests/` (30 pass), analysis-plan.md section 4 and its dated changes | ready |
| Method: data quality | Multi-member gzip finding, layer audit (7,170 layers, 1 affected, rescanned) | `lab/audit/tier1-gzip-members.jsonl`, `tests/test_multigzip.py` | ready |
| Method: test platforms | P1 default QEMU, P2 QEMU arm1176, P3 zero2w, P4 Zero W; protocol 1.0 to 1.10 | `lab/PROTOCOL.md`, `lab/proposals/`, baselines in `lab/workstation/`, `lab/zero2w/` | P4 missing |
| Result 1: prevalence | Primary outcome (analysis plan section 2) with Wilson intervals, three levels, tag and repository level, Docker Official Images apart | `results/tier1-enriched/` | **not computed**; needs the analysis script (section 2) |
| Result 2: causes | Origins, unique causes by SHA-256 and package, wheel tags, v6 digest equal to v7 | `results/tier1-enriched/` | not computed |
| Result 3: emulated startup (T7) | 138 of 541 flagged images SIGILL on P2 and never on P1; 0 of 114 clean controls; calibration held; mislabeled images not testable by emulation | `lab/runs/2026-11-17-sweep-1/`, `-sweep-2/`, NOTEBOOK T7 entry | data ready; tables to compute by script |
| Result 4: does emulation predict hardware | Controls on P1 to P3 agree; P2 against P4 2x2 table, PPV, NPV, kappa (analysis plan section 5) | runs P1-1, P2-1, P3-1; **P4 and the validation set (D2) missing** | blocked on Zero W |
| Result 5: runtime dispatch | libdav1d decodes bit-exact on P2 and P3 with 0 ARMv7-only instructions run under P2; probes show what QEMU traps | decode, probes, trace runs | P4 missing |
| Result 6: Raspberry Pi OS | T9: same 4 crypto files flagged in both releases, all with CPU checks; libwebp 1.5.0 on Trixie with its NEON check compiled out; T10: SIGILL 10/10 on P2, Bookworm fine, C override fine, trace pins `vldr d16` | `lab/osimages/`, `lab/webp/`, `lab/runs/2026-11-17-webp-E-1/`, `lab/trace/runs-webp/` | P3 and P4 runs missing |
| Result 7: intent (T8) | Was arm/v6 support intended or incidental | protocol 1.7 | **not started** (unblocked now) |
| Benchmarks | Board and emulation speed, for context only | bench runs P1, P2, P3 | P4 missing |
| Limits | Emulation is not hardware; T7 `running` is not "works"; mislabeled images untestable by emulation; build tags overstate for runtime dispatch; static scan cannot see hand-written `.inst` code; one build date per OS release; pull counts are not Pi Zero users | NOTEBOOK, analysis-plan section 7 | ready to write |
| Disclosure | What was reported to whom, and when | none yet | after P4, with your OK |
| Method: AI use | Which assistant, model, and setting; what it did and what I did; safeguards and the errors they caught (COPE: methods; ACM: methods, in detail; IEEE: acknowledgments) | `docs/ai-use.md`, NOTEBOOK corrections | ready; kept current |

## 2. Work that can be done before the Zero W is ready

1. **Analysis script** (`analysis/`): implements analysis-plan sections 1 to 6
   exactly, reads `results/tier1-enriched/` and the T7 records, writes tables as
   CSV and Markdown. Tests on small synthetic inputs. Section 5 waits for P4.
2. **Validation set (D2)**: needs a protocol addition, committed before any P4
   run. Strata from gap review D2, drawn from T7 results with a fixed seed. The
   analysis plan computes PPV and NPV only with at least 30 files on each side,
   which sets the minimum size. Cost to check first: pulls over the Zero W's
   2.4 GHz Wi-Fi (about 1 to 2.4 MiB/s measured on zero2w) and its SD card space.
3. **P4 expectations**: written before the first P4 run, for controls, T3, T5,
   T10, and the validation set (the P2 outcome is the prediction).
4. **T8** (protocol 1.7): collection script committed before it runs, then run.

## 3. Still open (not blocking the report)

- T6 build experiment (protocol 1.5): needs P4 for the native build.
- Secondary QEMU CPUs (expected table first).
- OpenSSL, NSS, libgcrypt: a few MOVW/MOVT, bit-field, and barrier instructions
  not yet placed inside a dispatched function. The P4 SSH login test
  (`sshd-session` links `libcrypto.so.3`) covers OpenSSL in practice.
- 217 tier 1 images without `os-release` (before any claim about base
  distributions).
- History step (PLAN section 3, step 3), tier 2, pilot rescan (gap review E3).

## 4. Before publishing

- **The dataset is not in git yet.** `results/` (tier 1 results, 17 MB enriched)
  and `data/raw/` (179 MB of API responses) are ignored. They go to Zenodo with
  the report. Check every file with the private pattern list first, including
  compressed ones, and review `data/raw/` as the notebook promised at 01:20.
- Rebuildable images (tools, decode, probe, webp): Dockerfiles and package lists
  are committed; the saved image files and their hashes go to Zenodo.
- README, CITATION.cff, and LICENSE updated for the release; a tag for the exact
  commit the report cites.
- Remove the workstation package holds when testing ends (NOTEBOOK 02:38).
