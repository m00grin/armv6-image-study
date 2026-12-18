# Use of AI in this study

Most of this study was carried out with an AI assistant. This page says which
one, how it was used, and what I did myself, so readers can judge the work with
that in mind. The report states the same in its methods section, as COPE [1] and
ACM's authorship policy [2] ask, with a short note in the acknowledgments as
IEEE's guidelines ask [3]. The assistant is not an author: it cannot take
responsibility for the work [1], and I am responsible for all of it, including
the parts it produced.

## Tool

- **Assistant:** Claude, made by Anthropic, used through Claude Code in the Code
  tab of the Claude desktop app on the Linux workstation described in the lab
  notebook. I also followed and answered the same session from a phone through
  the app's remote connection.
- **Model:** Claude Opus 5.5 (model ID `claude-opus-5-5`), with the effort setting
  "medium" selected in the app. The model ID is the one the session reports; the
  effort setting is what I selected.
- **Period:** from 2026-11-16 (plan and scanner) through the end of the study.
  Long sessions were automatically summarized by the app when they ran out of
  context, so the assistant sometimes worked from a summary of earlier steps.
  The notebook, the protocol, and the git history are the record; the chat
  transcripts are kept privately because they contain details of my home
  network.

## What the assistant did

Under my direction, in a shell on the workstation and over SSH to the test boards:

- wrote the code: the scanner (`armv6scan/`), test harnesses (`lab/harness/`),
  tools (`lab/tools/`), the analysis script (`analysis/`), and their tests
- ran commands: scans, emulated and board test runs, downloads, disassembly
- drafted documents: the plan, protocol versions and proposals, the analysis
  plan, the lab notebook, related work, the report, the plain-language summary,
  every message to maintainers, and this page
- coded all repositories in the content analysis (T12) as coder A, in a
  separate session
- posted, through the GitHub command-line login and the Gmail connection I had
  set up and after my approval of each text, the 24 first-round reports and
  five upstream reports (one by email)
- searched for and read sources; every cited source was checked against the
  source itself, not a search summary (notebook, 02:36 on 2026-11-17)

## What I did

- chose the question and approved the plan, every protocol version, and every
  test before it ran (each approval is quoted in the notebook or proposal)
- handled the hardware: flashing, cabling, power, reading labels
- typed every password and ran every `sudo` command; the assistant was never
  shown a password or token
- filed the libwebp report, posted the second-round reports, and posted every
  later reply by hand
- decided every judgment call that changed the study's direction or carried
  risk: what to run, what to rerun, what to publish, and whether to contact
  anyone

## Safeguards, and what they caught

- **Pre-registration.** Proposals and expected outcomes were committed before
  the runs they describe, so results could not steer the method. When a rule was
  read or changed after seeing data, the notebook and analysis plan say so.
- **Times from records.** Early on the assistant wrote estimated times into the
  notebook as if they were recorded. I caught it, the entries were corrected
  (commit 2fcd303), and from then on times come only from run records, commit
  times, file times, or logs.
- **Privacy checks.** A pattern check runs before every commit. It caught
  scratch paths with my user name, and the assistant found a home DNS address and
  a private network name that Docker copies into containers. None of these
  reached a commit; the check now also reads compressed files.
- **Its own errors are logged.** The notebook records the assistant's mistakes
  and their fixes as they happened, for example a join on the wrong key in the
  first analysis output, a duplicated image in the first validation draw, and a
  misclassified library in an early note.
- **Reviews by fresh AI sessions.** AI sessions that had not seen the work
  reviewed the report and summary on 2026-11-23 (`docs/claim-audit.md`
  section 10), on 2026-12-17 (four reviewers), and on 2026-12-18 (one using
  Anthropic's Data plugin, which recomputed the counts). Each finding was
  checked against its record before anything changed; the notebook lists
  them.
- **No co-author lines.** Commits carry my name only; the assistant's role is
  stated here instead of in commit trailers.

## References

[1] COPE Council, "COPE position: Authorship and AI tools," Committee on
Publication Ethics, Feb. 13, 2023, doi: 10.24318/cCVRZBms.

[2] Association for Computing Machinery, "ACM Policy on Authorship," updated May
14, 2026. [Online]. Available:
https://www.acm.org/publications/policies/new-acm-policy-on-authorship (accessed
Nov. 17, 2026).

[3] IEEE, "Author guidelines for artificial intelligence (AI)-generated text."
[Online]. Available:
https://open.ieee.org/author-guidelines-for-artificial-intelligence-ai-generated-text/
(accessed Nov. 17, 2026).
