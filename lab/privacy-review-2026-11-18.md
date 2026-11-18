# Privacy pre-pass, 2026-11-18 (read-only; nothing changed but the check script)

Before publishing, everything that would be public was read for personal or
network details. Values are never printed; only file names and counts.

## Found and fixed

- **The commit check had a gap.** `tools/privacy-check.sh` read only staged
  changes, and several commits on 2026-11-18 ran it before staging and then
  used `git commit -a`, so for those the check saw nothing. It now scans every
  change to tracked files against `HEAD`, staged or not (tested with a
  throwaway pattern on an unstaged edit: caught; clean tree: passes). The full
  scan below covers what those commits contain.

## Scanned, clean

- **Every tracked file at HEAD**, text and decompressed `.gz`, against the
  private pattern list (12 values, kept outside the repository): no match.
- **All history** (every added line in every commit on every branch): no match.
- **Commit metadata:** author and committer emails are the GitHub no-reply
  address only.
- **`results/` and `data/raw/`** (3,419 files, 210 MB, to go to Zenodo; not in
  git), including decompressed files: no pattern match, no `/home/<user>`
  path, no address in the home network's range, no Tailscale-range address,
  no authorization header or token.

## Looked at by hand (heuristic sweep), all third-party public data

- Private-range IPv4 strings in `data/candidates.csv`: parts of other people's
  public image names (for example an image named after a device address).
- `/home/...` paths: paths inside third-party containers (`/home/abc`,
  `/home/cisa`, `/home/routinator`), from their output.
- MAC-like strings in `lab/runs/2026-11-17-sweep-1/output.tar.gz`: a Consul CA
  key fingerprint printed by a third-party image.
- Email addresses: maintainers' public addresses in package metadata (pip
  reports), image descriptions, and READMEs.
- The study owner's name: only as author (`.zenodo.json`, `CITATION.cff`,
  `LICENSE`, `PLAN.md`) with the ORCID, which is intended.

## Still to do before publishing

- The same scan once more on the final commit and the final Zenodo files.
- `cache/` (fetched README and Docker Hub texts, other people's text) stays out
  of the release, as protocol 1.12 section 3 says; only hashes are published.
