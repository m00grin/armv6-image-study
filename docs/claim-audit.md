# Claim audit: report and plain-language summary

Every number, factual claim, citation, and file path in
`docs/report.md` and `docs/summary.md`, traced to its record. Done
2026-11-23 (UTC) after repeated read-throughs kept finding problems, together
with an independent review by a fresh AI session that had not seen the study
before (its findings are merged in section 10, which supersedes an "ok" above where
they differ). Status: **ok** (the record
says so), **fixed** (corrected in the text, how in the note), **open**
(needs a decision).

## 1. Regeneration from a clean clone

A fresh `git clone`, plus the release data (`results/`, `cache/claims/key.json`),
then every generator run again:

| Output | Generator | Result |
|---|---|---|
| `analysis/out/tier1-analysis.md`, `primary.csv` | `analysis/analyze.py` | identical, **after a fix**: the re-push check read `cache/manifests/` (git-ignored) and, without it, silently removed 0 tags instead of 158. Now it stops with an error, and the release plan ships the 12 MB of manifests with the data |
| `analysis/out/causes.md` | `analysis/causes.py` | identical |
| `lab/intent/t8-analysis.md` | `lab/tools/intent-analyze.py` | identical |
| `lab/validation/t11-analysis.md`, `t11ext-analysis.md` | `t11-analyze.py`, `t11ext-analyze.py` | identical |
| `lab/sweep/secondary-1.14.md` | `secondary-analyze.py` | identical |
| `lab/claims/t12-analysis.md` | `claims-analyze.py` | identical |
| Scanner tests | `pytest tests` | 40 of 40 pass |

Repeated 2026-12-17 from a clean clone of 3bea4f9, offline (no network
namespace): every output above identical, 40 of 40 tests pass, and three more
outputs identical: `lab/build/t6-results-1.15.md` (`lab/tools/t6-analyze.py`),
`lab/claims/t12-agreement.md` (`claims-analyze.py` without `--settled`, first
18 lines), and `lab/sweep/t7-images.csv` (`lab/harness/sweep.py select`).
`analysis/causes.py` imports `analyze` from its own folder, so it runs with
`python3 -E -s`, not `-I`.

## 2. Abstract and introduction

| Claim | Record | Status |
|---|---|---|
| 1,685 tags; "ARMv7 code" in 541 (32.1%) | tier1-analysis; recount from `results/tier1-enriched` | **fixed** (review 1): 516 (30.6%) have ARMv7 code; 25 more are only mislabeled; 541 statically broken |
| 8.9% to 26.8% | t11ext-analysis §2 | **fixed** (review 28, 29): numbers right, now called two model scenarios; mislabeled tags noted (10.4% to 27.0% if all fail) |
| Go 95 of 138, wheels 33 of 138 | causes.md | ok; **fixed** (review 13): wheels no longer attributed to QEMU as fact |
| BuildKit change: image runs on the board | results-1.19 R7 (T2 ok 5 of 5) | ok |
| 18.1% against 29.6% | t12-analysis §3 (21/116, 63/213) | ok |
| 7 of 24 acted "within two days" | sent.jsonl, responses.md | **fixed**: certbot_dns_duckdns's fix commit was 48.7 h after the report and the issue closed at 49.4 h, so now "by 2026-11-20, two days after" |
| libwebp fixed "two days after my report" | report 2026-11-19 02:05, commit 2026-11-20 22:20 (GitHub API) | **fixed**: about 44 hours, "within two days" |
| ARM1176JZF-S is ARMv6KZ, no Thumb-2, NEON, VFPv2 | [13]; protocol §2 | ok |
| ph-intercept 1.5.4 "crashed on a Pi Zero with 'Illegal instruction'" | C1 on P4 (`lab/runs/2026-11-17-P4-1`): T1 runs to the limit, T2 SIGSEGV (139) 5 of 5; commit [3] says "can hit illegal instructions" | **fixed**: the author found it by inspecting the image, not from a crash (2026-11-23); text now gives C1's SIGSEGV |
| References [1] to [15] | links fetched 2026-11-23: all 200 (Stack Overflow refuses scripts; checked through its API); DOIs resolve, titles, authors, pages match | ok |
| Related-work statements [8] to [12] | the sources themselves (Stack Overflow answer read in full) | ok |

## 3. Section 2, design

| Claim | Record | Status |
|---|---|---|
| Protocol 1.0 to 1.20, T1 to T13 table | PROTOCOL.md version history and §5 | ok |
| 181 / 146 / 19,963 / 1,000 Quay / 952 GitHub (50+ stars) | notebook 2026-11-17 01:20, line 69 | ok |
| Candidates start 23:07 | notebook: "About 23:07" | **fixed**: "about 23:07" |
| 561,179 candidates; 1,496 repos, 1,819 tags; 105 moved; 1,714 in 1,402 | notebook 01:22, 02:56, 03:01 | ok |
| Scan 04:17 to 10:05; 29 excluded (6, 23) | notebook 04:17, 10:04:58; tier1-analysis §1 | ok |
| 3 tags through `mirror.gcr.io` | notebook: 7 of 23 objects from the mirror, 16 from Docker Hub | **fixed**: "fetching what it could through" |
| "all 7,170 layers audited and the affected images rescanned" | notebook 10:16: one layer, one image, already rescanned | **fixed**: says one layer, one image |
| Pilot check (1.5.4 flagged, 1.5.5 clean) | docs/pilot.md | ok |
| 2.2 table (1,685; 1,380; 41/1,370/274; 315; 602,450; 494/66) | tier1-analysis §2; notebook 03:01 | ok |
| 40 tests (now 29 scanner tests); verdict definitions | `pytest`; `armv6scan/elfarm.py` `armv6_verdict` | **fixed** (review 40): 11 of the 40 test the analysis tools |
| 26 mislabeled, 105 bundled | notebook 10:32 | ok |
| P1 to P4 | PROTOCOL.md §2 | ok |

## 4. Section 3, results

| Claim | Record | Status |
|---|---|---|
| 3.1 table, origins (352, Alpine 269), 512 wheel files, 42 distributions, sensitivity rows | tier1-analysis §2, §3, §6 | ok |
| 138 crash in all 5 runs, 56 of 99, 114 controls none | sweep-1 runs.jsonl (all 138 have 5 runs on each platform); recomputed | ok |
| T11: 58 / 55 compared, agreement and kappa, 25 of 30, 29 of 30, 46 of 46, no mixed outcomes | t11-analysis, t11ext-analysis | ok |
| Two extension images refused on the workstation | t11ext rows 19, 25 (infra 125) | ok |
| trilium-cn and mediatracker trap at CBZ | notebook: faultdiag-P4-2/3 registers | ok |
| 3.2.3 range and 179 tags, 7.1 to 35.0 | t11ext-analysis §2 | ok |
| add.w probe P1/P3 exit 1, P2 SIGILL, P4 exit 0 | probes113 runs, 5 each | ok; run records now cited |
| SIGSEGV in "9 of the 23", "as in" the frame_dummy cause | t11ext table (9 recounted); diagnosis is of controls C1 and C3 only | **fixed**: says the 9 were not diagnosed one by one |
| CBZ, IT probes | probes114 runs, 5 each | ok; run records now cited |
| QEMU fix versions, binfmt 10.2.3, Ubuntu 8.2.2, E1 to E3 | qemu-cbz-it-status.md; results-1.18 | ok |
| arm1136 / arm11mpcore / arm1136-r2 | secondary-1.14 | ok |
| Cause table | causes.md | ok |
| 21 of 34 Go, 7 wheels | disclosure-plan §5 (recounted: 21, 7, 2 Node, 4 other) | ok |
| T6 table, 16 cells | t6-results-1.15 | ok |
| B5, B6, B7 | results-1.18, results-1.19 | ok |
| Go default ARMv7 [15]; Docker example; 9 projects | Go docs; notebook 2026-11-18 | ok |
| go2rtc and the two Storj projects set GOARM | responses.md | ok |
| T3 60 of 60 on P4 | decode-P4-1 (6 clips x 10) | ok |
| libwebp7 SIGILL 10 of 10, Bookworm decodes, check forced off decodes | webp-P4-1, webp-P4-2 (force_c runs) | ok |
| 3.3.4: 39 of 73, 37 owners | t8-analysis exploratory section | ok |
| 3.4 table, kappa, 37 of 39, 39 of 40, four differences | t12-analysis, settled.csv | ok (corrected earlier today) |
| −12.4 (−21.2 to −2.5) with coder B's readings | not in t12-analysis; notebook 2026-11-19; recomputed here (21/116 against 65/213, Newcombe) | **fixed**: citation now names the notebook |
| 73 of 117 "intended"; 18 of 117 (15%) | t8-analysis | ok |
| NetAlertX #527 and #1648 facts | the threads, read 2026-11-23 | ok; added that the discussion moved to #1694 |
| 32 modules from armv7l wheels | disclosure-drafts (the #1694 comment) | ok |

## 5. Sections 4 to 7 and the statement

| Claim | Record | Status |
|---|---|---|
| 34 images, 24 contacts, 2026-11-18, 30 days | sent.jsonl, disclosure-plan | ok |
| 5 fixed, 2 dropped; vals-operator v0.13.0 | responses.md | ok |
| Three fixed images run on the Zero W | fixcheck runs | ok |
| libwebp, Debian #1154426, T13 | results-1.20; responses.md | ok |
| docker/docs#26675 open, not merged | `gh pr view` 2026-11-23 | ok |
| BuildKit #7447, binfmt #372, Raspberry Pi #122: no reply | GitHub API 2026-11-23: 0 comments | ok |
| Debian: no reply | the bug page now shows a bot challenge; last read earlier on 2026-11-23 | ok as of that read |
| 17 of 24 not acted | 24 − 7 | ok |
| Section 5 and 6 statements | sections above; 11,963 = 11,371 + 592 | ok |
| Conclusion | as abstract | **fixed** with the abstract |
| Funding and competing interests | the author, 2026-11-23 | ok |

## 6. Summary against the report

Every statement in `docs/summary.md` was matched to a checked report claim.

| Summary claim | Status |
|---|---|
| "I ran the same images, five times each, on" all four platforms | **fixed**: every flagged image ran on the two QEMU settings, a selected set on the boards |
| "Within two days", "Two days later" | **fixed** as in the report |
| ph-intercept "crashed ... with 'Illegal instruction'" | **fixed**, as in the report |
| All other numbers (1,685; a third; 99, 6%; 5 of 41; 138 of 541; 29 of 30; 34; 46 of 46; 95, 21, 9, 33; 10 of 10; 18% against about 30%; 7 of 24; three fixed images) | ok |

## 7. Other files touched

- `lab/webp/upstream-status.md` dated the libwebp report 2026-11-18; it was
  sent 2026-11-19 02:05 UTC. Fixed.
- `README.md` "Within two days": fixed as in the report.

## 8. Open, for the author (both resolved)

1. **How ph-intercept 1.5.4's bug was first noticed.** Resolved
   2026-11-23: the author found it by a check of the image, not a crash.
   Report, summary, and related-work.md now say so.
2. **22 images confirmed broken by the extension (protocol 1.17) were never
   disclosed.** The extension ran 2026-11-19 to 20, after the 2026-11-18
   disclosure, whose scope was T11's 34. `lab/validation/t11ext-analysis.md`
   names them and goes public at release. Decided 2026-11-23 by the author:
   disclose now, no redaction; names publish on 2026-12-18 as planned, about
   25 days after contact, and the report says so. Drafts for approval:
   `lab/outreach/disclosure-ext-drafts.md` (9 new issues; 5 images are covered
   by earlier reports to the same maintainers, 4 have no public channel, 2 are
   in dormant projects and not contacted, 1 no longer has arm/v6). Posted
   2026-11-24 by the author; report section 4 and the summary updated.

## 8b. Additions on 2026-11-24 (second round and python_in_bottle)

| Claim (report section 4, summary, README) | Record | Status |
|---|---|---|
| Extension confirmed 22 more not yet reported | t11ext-analysis (25 faulting on P4) minus the 34 in disclosure-plan §5 | ok |
| 10 images reported in 9 issues on 2026-11-24 | sent.jsonl (9 entries, 02:25:03 to 02:29:00Z); faucet's issue covers 2 images | ok |
| About 24 days before publication | 2026-12-18 minus 2026-11-24 | ok |
| Other 12: 5 covered, 4 no channel, 2 dormant, 1 dropped arm/v6 | disclosure-ext-drafts.md table, recounted | ok; **fixed**: "same build" did not fit pi.alert (deprecated, same cause) |
| Six images not reported | 4 + 2 | ok |
| python_in_bottle fixed the same day as suggested | issue #4: posted 02:28:31Z; PR #5 (charset-normalizer from source on ARMv6) merged 08:23Z | ok; "same morning" in the summary was ambiguous across time zones, now "same day" |
| Fixed image runs on the Zero W, 5 of 5; both modules import | fixcheck-P4-1 (T1, T2 `cd`), fixcheck-P4-2 (`cd` and `md`), predictions committed first (5d8e9c5, bfbd73b) | ok; second run now cited |
| Summary: the rest "could not be reached" | the 2 dormant projects were not contacted by choice | **fixed**: categories listed |
| Upstream states (docs PR open; BuildKit, binfmt, Raspberry Pi no replies; libwebp newest release v1.6.0) | GitHub, 2026-11-24 | ok |

## 9. Not checked here

- The contents of the raw API responses and scan results themselves (the
  scanner's tests and the pilot check cover the scanner; the audit checks
  that reported numbers follow from the results).
- Claims inside docs/related-work.md beyond the five now cited.

## 10. Independent review (fresh AI session, 2026-11-23)

The reviewer had no context from this conversation and was asked to find
anything wrong, unsupported, inconsistent, overstated, or unclear. 49 findings
(numbering as in its report, kept with the audit notes). I checked each against
the record before acting; every one I checked held.

| # | Finding (short) | Resolution |
|---|---|---|
| 1 | 541 are not all ARMv7 code; 26 of the 99 at start are mislabeled | fixed: 516 (30.6%), plus 25 mislabeled only; definition of "broken at start" now includes mislabeled |
| 2 | Summary: "told privately" | fixed: public issues (disclosure-plan §2) |
| 3 | "no image is named in public before 30 days" | fixed: "this report names no image before..." |
| 4 | More than 34 confirmed broken; extension images not disclosed | **open** at the audit, resolved 2026-11-24 (section 8, item 2); summary now says the 34 are the reported ones |
| 5 | Pre-registered SIGILL-only comparison missing | fixed: 81.0%, kappa 0.626, 22 of 30, and why 1.13 widened it |
| 6 | Re-push described as a subset rule | fixed: "exactly the same arm/v6 layers" (an error I introduced earlier today) |
| 7 | gzip loss "silent", "affected images" | fixed |
| 8 | Conclusion: all 7 made the fix | fixed: 5 fixed, 2 dropped arm/v6 |
| 9 | "Built the way Raspberry Pi OS builds it" | fixed: CMake in Trixie, without Debian's packaging |
| 10 | "one proposal each" | fixed: "most have a proposal" |
| 11 | T1 limit 60 s | fixed: 30 s; 60 s in T7 and T11 |
| 12 | "misses two classes of fault" | fixed: "differs from the real CPU in two ways" |
| 13 | Wheels attributed to QEMU without evidence | fixed in abstract, 3.3, conclusion, summary: the pattern fits; build hosts not checked |
| 14 | "most flagged libraries safe"; trace coverage caveat missing | fixed: one library tested; 20% to 24% coverage stated |
| 15 | −12.4 not in the cited file | fixed: cites the notebook; recomputed in this audit |
| 16 | Data "are in the repository" | fixed: availability says what goes where at publication; status line names the released data |
| 17 | Summary: QEMU "the default, built-in way" | fixed: Docker docs' own wording, including its advice to prefer native or cross-compiling |
| 18 | Summary: "Most got the label by copying" | fixed: 39 of 73 with visible build files share a list; "suggests" |
| 19 | Runtime-neutral claim untested | fixed: "should carry over"; netalertx noted |
| 20 | "Developers rarely build on hardware"; "which many developers copy" | fixed: removed or reworded |
| 21 | SIGSEGV mechanism for the 9; diagnostic run cited as result | fixed: exploratory, "not a result run" |
| 22 | "upper bound" despite known misses | fixed: "mostly overcounts", libwebp `mixed` and blinktd named |
| 23 | blinktd not mentioned | fixed |
| 24 | "broken at start" definition omits mislabeled | fixed |
| 25 | netalertx-dev counted as a wheel case | fixed: noted it failed for another reason first |
| 26 | Abstract hedges, body categorical; splits not shown | fixed: splits given, clean-control comparison not clear |
| 27 | 18 of 117 against 21 of 116 unexplained | fixed: automatic keyword match against the two-coder reading |
| 28 | Lower end gives mislabeled 0 | fixed: stated, with 10.4% to 27.0% if all fail |
| 29 | Range reads as an interval | fixed: "two model scenarios" in report and summary |
| 30 | "does not cry wolf" | fixed: "rarely misses"; false alarms named |
| 31 | "crashes the operating system" | fixed: programs crash |
| 32 | "same images on all four" | fixed (also found in this audit) |
| 33 | "within two days" | fixed (also found in this audit) |
| 34 | BuildKit fix scope | fixed: builds under QEMU in BuildKit |
| 35 | Post-data analysis rules not disclosed | fixed: named in section 2 and the summary |
| 36 | B5's missed prediction not described | fixed |
| 37 | R118 settlement did not match coder A | fixed |
| 38 | Mirror wording; Quay "searched" | fixed |
| 39 | Stack Overflow answer's hedge | fixed |
| 40 | 40 tests include 11 analysis tests | fixed: 29 scanner tests |
| 41 | "GitHub source found" means found through workflows | fixed |
| 42 | "trap" vs SIGTRAP | fixed: "get SIGILL" |
| 43 | 2.2 mixes frozen and analyzed denominators | no change: rows are labeled "(frozen)" |
| 44 | "last 12 months" without "where known" | fixed |
| 45 | 117 flagged were a random 117 of 332 | fixed |
| 46 | CBNZ not probed | fixed: says so; cites the QEMU fix |
| 47 | Summary's mislabeled description | fixed |
| 48 | Summary says images, report tags | fixed: a terms entry |
| 49 | Short paths | fixed: `data/` prefix |
