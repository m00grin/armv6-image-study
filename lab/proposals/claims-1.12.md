# Proposal for protocol 1.12: how loudly does each image claim ARMv6 support? (T12)

**Status: approved 2026-11-17 as protocol 1.12** (approval in chat: "Yeah this
is good", answering whether to approve it as written). Written (eaf81c1) after T8. T8's term
matching, and a first exploratory split of the crashing repositories by claim
level (seen in chat before writing this, and recorded in the notebook), are
known. This test measures the same question more carefully. Its rubric, sample,
and analysis are fixed here, before any repository is read for it.

## 1. Why

Every image in this study claims arm/v6 implicitly: its index lists
`linux/arm/v6`, and Docker Hub shows that platform. What differs is whether the
publisher also says so in words. A crash in an image whose documentation names
the Pi Zero breaks a promise made to the people it was meant for; a crash in an
image that only inherits arm/v6 from a copied platform list does not. T8's
automatic term matching cannot tell these apart well: it misses wording such as
"all Raspberry Pi models", cannot see a platform table drawn as an image, and
cannot tell support from a warning.

## 2. Rubric (fixed now)

Each repository gets one level, the strongest claim found in its sources:

| Level | Name | The documentation... |
|---|---|---|
| 3 | hardware claim | names an ARMv6 board or CPU as supported: Raspberry Pi Zero or Zero W, Pi 1 (A, B, A+, B+), Compute Module 1, ARM11 or ARM1176, BCM2835; or says it runs on "all" or "any" Raspberry Pi models |
| 2 | platform claim | names arm/v6 as a supported or built platform: `linux/arm/v6`, `arm/v6`, `armv6`, `armv6l`, `arm32v6`, or a table or list of platforms that includes it |
| 1 | vague | mentions Raspberry Pi without a model, or 32-bit ARM in general (`arm`, `arm32`, `armhf`, "ARM devices") |
| 0 | none | none of the above |

Plus two flags, recorded next to the level:
- **disclaims:** says ARMv6 or a Pi Zero is not supported, untested, or known to fail
- **unreadable:** the sources could not be read (none exist, or they failed to load)

Where it is unclear, the lower level is chosen, with a one-line reason.

## 3. Sources (fixed now)

For each repository, exactly two: its Docker Hub description (Docker Hub
repositories), and the README on the default branch of its GitHub source
repository (from the image's `org.opencontainers.image.source` label, as in T8).
No other pages. The text is fetched once into a local folder that is not
committed, since it is other people's text; the records keep each source's URL,
fetch time, SHA-256, and for READMEs the commit it came from.

## 4. Sample (fixed now)

From the 560 repositories of T8, grouped as in T8 (crashes on P2 / flagged, no
crash / clean control): all 117 crashing, a random 117 of the 332 flagged with no
crash, and all 111 clean controls: 345 repositories. Seed 20261119.

## 5. Coders and blinding

- **Coding sheet:** the 345 repositories in random order (seed 20261119), with
  only the repository name and the links to its two sources. No group, no T7
  outcome, no scan verdict, no image tag.
- **Coder A, every repository:** a fresh Claude session (Claude Opus 5.5), started
  for this task alone, given only the rubric, the sheet, and the fetched texts in
  a folder outside the repository, and told not to read anything else. This
  session (which has seen T7 and T8) does not code. The instruction and the
  session's tool calls are kept, so it can be checked that it read nothing else.
- **Coder B, a random 40 of the 345** (seed 20261119), drawn before coder A starts:
  me, from the same sheet and sources, without seeing coder A's codes.
- Not fully blind: both coders may recognize some repository names from earlier
  work in this study. Reported as a limit.

## 6. Analysis

- Agreement on the 40: Cohen's kappa, weighted (linear, since the levels are
  ordered) and unweighted, before any discussion. Then the two of us settle each
  disagreement, and the agreed code replaces coder A's for those 40; the report
  gives both the before and after counts.
- Main result: the share at each level, per group, with Wilson 95% intervals; and
  the share with an explicit claim (level 2 or 3) in crashing against
  non-crashing repositories (flagged-no-crash and clean together, and each
  apart), as a difference with a Newcombe 95% interval. Two-sided; no direction
  is assumed.
- Repositories marked unreadable are counted and left out of the shares.
- Disclaimers are reported separately and never counted as a claim.

## 7. Cost and order

- Coder B: 40 repositories, probably 1 to 2 hours in total.
- Fetching: 345 Docker Hub requests at least 1 s apart, and up to 345 GitHub
  README reads (already within T8's limits).
- Order: proposal approved, then the sheet, both samples, and the fetch committed
  (hashes only), then coder B's 40 and coder A's 345 in either order, without
  either seeing the other's codes, then the comparison.

## Amendment 1.12.1 (2026-11-17, before any coding)

Asked for in chat after the sheets were made ("do better on this list before i
take my crack at it pls / get it as ready and complete as you can and check all
links / do some legwork"). No repository had been coded by either coder.

- **Sources, one addition to section 3:** for a GHCR image whose config has no
  GitHub source label, the repository that GitHub itself links the package to
  (read from the public package page, which GitHub serves under that
  repository's path) is used as its GitHub source. Nothing else changes: Docker
  Hub repositories without a label still have only their Docker Hub description.
- **Link check:** every Docker Hub and pinned README link given to the coders is
  requested once and its status recorded.
- **Drift record (context only, not shown to coders):** whether each sampled tag
  still points to its frozen digest today, and if not, whether it still lists
  linux/arm/v6. The study's results stay tied to the frozen digests.
- Both coders get the same completed sources. Tool:
  `lab/tools/claims-sources.py`.

## Planned follow-up, exploratory (added 2026-11-17, before any T12 result)

Prompted by a coder finding, outside the coding sources, where one sheet
repository's code actually lives (a subdirectory of a monorepo under another
name, with an older archived repository; the image has no source label and an
empty Docker Hub description).

- After both coders finish, and not before, the repositories coded "unreadable"
  get a manual source search: their real source repository, found by hand
  (links in other documentation, organization pages, archived repositories),
  with each step recorded.
- Their documentation is then coded with the same rubric, labeled exploratory,
  and reported apart from T12's result. It shows whether "unreadable" hides
  claims, or is mostly projects that never documented their images.
- The report states the limit either way: T12's shares describe repositories
  whose sources are findable from the image or its registry page; 25 of 345 were
  not.
- Coding stays on the fixed sources only: sources found outside them are never
  used for T12's codes.

## Amendment 1.12.2 (2026-11-17, before coder A; coder B had coded 3 of 40)

Asked for in chat: "you sure all them are good? i told you to do legwork and make
it gapless homie / this is RESEARCH". After 1.12.1, 151 Docker Hub repositories
still had no GitHub source, because their images carry no source label; coders
would see only the Docker Hub description for them, though most projects keep a
repository. This amendment finds that repository by fixed rules, with evidence,
for every repository on the sheet that has none. It replaces the "planned
follow-up" above for these repositories: the search happens now, before coding.

**Rules, applied in order, for each repository without a GitHub source:**

1. Candidates: every GitHub repository linked from its Docker Hub description,
   plus every repository returned by GitHub code search for the exact image name
   (`"<namespace>/<name>"`, up to 100 results).
2. A candidate **builds the image** when the exact image name appears in one of
   its build files: `Dockerfile*`, `.github/workflows/*`, `Makefile`,
   `docker-bake.hcl`, `.drone.yml`, `.gitlab-ci.yml`, `.travis.yml`, `hooks/*`,
   `*.sh`, `docker-compose*`. If several build it, prefer the one linked from the
   Docker Hub description, then the one whose owner matches the Docker Hub
   namespace, then the one with the most stars.
3. Otherwise, a candidate linked from the Docker Hub description whose README or
   any file names the exact image is accepted as **documents the image**, if it
   is the only such candidate.
4. Docker's per-architecture official namespaces (`arm32v6/<name>` and the like):
   the source is `docker-library/<name>`, the repository Docker's official-images
   program builds them from.
5. Otherwise, a manual search, every step logged (URLs looked at, what each
   showed). A repository is accepted only with a written back-reference: one of
   its pages names the exact image, or the Docker Hub page links it as the
   source. Otherwise the repository stays "no linked source", with what was
   tried.

Every accepted source records its rule and evidence (file path or URL). Coding
uses only these sources, as before. If one of coder B's 3 coded repositories
gains a source, coder B recodes it, and the notebook says so.

**Revision to rule 2, before the search ran** (one test query only, for
`hehety/nginx`, returned a dataset repository whose Dockerfiles use that image in
`FROM` lines; under rule 2 as written it would have counted as building it):
a candidate **builds the image** only when the exact image name appears in a CI
or build-script file (`.github/workflows/*`, `Makefile`, `docker-bake.hcl`,
`.drone.yml`, `.gitlab-ci.yml`, `.travis.yml`, `hooks/*`, `*.sh`) in a tagging or
pushing context (the matched text contains `-t `, `--tag`, `tags:`, `images:`,
`push`, `repository:`, or an `IMAGE`-style variable), **and** the candidate is
linked from the Docker Hub description or owned by the Docker Hub namespace.
Dockerfiles and compose files do not count: they name the images they use.

**Revision 2, after the rule-based pass and before any of its sources reached a
coder.** A check of all 62 automatic picks found wrong ones: repositories that
use, pull, chart, or document an image were taken as its source (for example
`cytopia/bind` -> `cytopia/devilbox`, `hashicorp/vault-k8s` -> `hashicorp/vault-helm`,
`arm32v6/nats` -> `docker-library/docs`). So the automatic picks become
**candidates only**, and every source, for all 151 repositories, is accepted only
after this verification:

- Candidates: the automatic pick; every repository linked from the Docker Hub
  description; and, under the Docker Hub namespace as GitHub owner, repositories
  named `<name>`, `docker-<name>`, `<name>-docker`, `docker_<name>`.
- Official images (`library/<name>`, and the per-architecture namespaces such as
  `arm32v6/<name>`): the `GitRepo` named in `library/<name>` of
  `docker-library/official-images` is the source.
- A candidate is **verified as publishing the image** when one of its CI or build
  files (read directly, not through search) builds, tags, or pushes the exact
  image name. Otherwise it is **verified as documenting the image** when its
  README tells users to pull or run the exact image and the repository contains
  a Dockerfile.
- Among verified candidates: publishing beats documenting, then owner = Docker
  Hub namespace, then linked from Docker Hub, then most stars.
- No verified candidate: "no linked source", with every candidate and why it
  failed recorded.

**Ranking fix (revision 2):** among verified candidates of the same kind, a
repository whose name matches the image's name (`<name>`, `docker-<name>`,
`<name>-docker`, `docker_<name>`, ignoring case) is preferred before stars. Found
on review: `devilbox/nginx-mainline` went to `devilbox/docker-php-fpm` (more
stars; its README lists sibling images) over the verified
`devilbox/docker-nginx-mainline`. Decisions are re-ranked from the logged
candidates, with no new search.
