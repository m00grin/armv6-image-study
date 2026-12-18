# Disclosure plan (2026-11-18)

Carried out: the 24 first-round messages were sent on 2026-11-18, 19:07 to
19:20 UTC (`disclosure-drafts.md`, `sent.jsonl`). Written before anything
was sent.

**Decision (in chat, 2026-11-18):** "Contact maintainers first", meaning keep
the README's promise that maintainers are contacted privately, with a
suggested fix, before the report names any image. Every message below needs
the study owner's explicit yes before it is sent, one by one or as a reviewed
batch.

## 1. Scope: decided, option B (in chat, "All 34 confirmed")

| Option | Who is contacted | Count |
|---|---|---|
| A | Images the report text names: netalertx-dev, trilium-cn, mediatracker | 3 images, 3 maintainers |
| **B (my suggestion)** | Every image confirmed broken on the real Zero W in T11 (CPU fault, or netalertx) | 34 images, 26 owners (HashiCorp's 8 under one contact) |
| C | Every image the dataset flags | 449 repositories: not practical one by one |

The public lab records already name all 66 T11 images, and the dataset names
every flagged tag. So under A or B, the README's promise is narrower than what
the release shows. Whatever is chosen, the README sentence should say exactly
which images get contacted (for example: "images confirmed broken on a real
Pi Zero W"), and that the full dataset lists every scanned tag.

## 2. Channel: decided, public GitHub issues (in chat, "Public GitHub issues")

The README's promise was changed from "contacted privately" to "contacted
directly, with a GitHub issue", to match. Issues are opened from the study
owner's account, each only after a yes in chat.

The README says "privately". For a build bug (not a security hole), the usual
place is a public GitHub issue. Private options, and their costs:

- **Email** to an address the project publishes (README, `SECURITY.md`,
  package metadata). Costs: it shows the sender's address to the maintainer;
  not every project lists one.
- **GitHub private vulnerability reporting**, where a repository enables it.
  Not meant for non-security bugs. I would not use it.
- **A public issue**, if the promise is changed to "contacted directly"
  rather than "privately". Least effort for maintainers, and the usual norm.

## 3. Waiting time to decide

My suggestion: 30 days from the message before the report names the image,
or less if the maintainer replies that it is fixed or that they do not mind.
The libwebp report follows its own plan (`libwebp-report-draft.md`).

## 4. Message template (draft)

> Subject: linux/arm/v6 image `<image>` crashes on a Raspberry Pi Zero W
>
> Hi, I'm running a study of `linux/arm/v6` container images
> (`<repository link once public>`). Your image `<image>` (arm/v6 manifest
> `<digest>`) contains `<file>`, which is `<cause>`. On a Raspberry Pi Zero W
> (ARMv6, the CPU arm/v6 targets) it `<result>`, in 5 of 5 runs.
> Under QEMU's default CPU it runs, which is likely why CI does not catch it.
>
> A likely fix: `<fix>`. Or, if no one uses it on ARMv6, drop `linux/arm/v6`
> from the platform list.
>
> I plan to publish the study on `<date>`. It will name affected images, and I'd
> like to say whether this one is fixed. No reply is needed. Happy to test a
> new build on the board.

## 5. The facts per image (from T11 and the scan records)

"Suggested fix" is a first guess from the file's origin. Before any message,
each is checked against the project's own build files. For example, a Go
binary the image downloads from another project's release cannot be fixed
with the image's own `GOARM`.

| T11 # | Image | Zero W result | Cause | Suggested fix |
|---|---|---|---|---|
| 1 | `ghcr.io/olareg/olareg:alpine` | T1 SIGILL; T2 SIGILL | Go binary built with GOARM=7 | set GOARM=6 for linux/arm/v6 |
| 2 | `theohbrothers/docker-terraform:1.15.9` | T1 SIGILL; T2 SIGILL | Go binary built with GOARM=7 | set GOARM=6 for linux/arm/v6 |
| 3 | `silkeh/alertmanager_matrix:0.6.1` | T1 SIGILL; T2 SIGILL | Go binary built with GOARM=7 | set GOARM=6 for linux/arm/v6 |
| 4 | `theohbrothers/docker-kubectl:1.28.15` | T1 SIGILL; T2 SIGILL | Go binary built with GOARM=7 | set GOARM=6 for linux/arm/v6 |
| 5 | `kjanat/chatlogger-api-worker:latest` | T1 SIGILL; T2 SIGILL | Go binary built with GOARM=7 | set GOARM=6 for linux/arm/v6 |
| 6 | `uozi/nginx-ui:latest` | T1 SIGILL | compiled for ARMv7 (other, system) | compile for ARMv6 (-march=armv6 or the distro default) |
| 7 | `ghcr.io/sentriz/gonic:latest` | T1 SIGILL; T2 SIGILL | Go binary built with GOARM=7 | set GOARM=6 for linux/arm/v6 |
| 8 | `kmb32123/youtube-dl-server:latest` | T1 SIGSEGV; T2 SIGSEGV | Python wheel tagged armv7l (cp315-cp315-musllinux_1_2_armv7l) | build these packages from source on arm/v6 (PIP_NO_BINARY), or build on the device |
| 9 | `alexxit/go2rtc:latest` | T1 SIGILL; T2 SIGILL | Go binary built with GOARM=7 | set GOARM=6 for linux/arm/v6 |
| 10 | `storjlabs/linksharing:latest` | T1 SIGILL | Go binary built with GOARM=7 | set GOARM=6 for linux/arm/v6 |
| 11 | `regclient/regsync:latest` | T1 SIGILL | Go binary built with GOARM=7 | set GOARM=6 for linux/arm/v6 |
| 12 | `storjlabs/gateway:latest` | T1 SIGILL | Go binary built with GOARM=7 | set GOARM=6 for linux/arm/v6 |
| 13 | `ghcr.io/digitalis-io/vals-operator:latest` | T1 SIGILL | Go binary built with GOARM=7 | set GOARM=6 for linux/arm/v6 |
| 14 | `ghcr.io/bl4ko/netbox-ssot:latest` | T1 SIGILL | Go binary built with GOARM=7 | set GOARM=6 for linux/arm/v6 |
| 15 | `portainer/pause:3.9` | T1 SIGSEGV | compiled for ARMv7 (other) | compile for ARMv6 (-march=armv6 or the distro default) |
| 16 | `ghcr.io/jokob-sk/netalertx-dev:26.10.28` | T1 exit 126; T2 exit 1 | Python wheel tagged armv7l (cp314-cp314-musllinux_1_1_armv7l) | build these packages from source on arm/v6 (PIP_NO_BINARY), or build on the device |
| 17 | `msroest/sabnzbd_exporter:latest` | T1 SIGSEGV; T2 SIGSEGV | Python wheel tagged armv7l (cp313-cp313-musllinux_1_2_armv7l) | build these packages from source on arm/v6 (PIP_NO_BINARY), or build on the device |
| 18 | `ghcr.io/infinityofspace/certbot_dns_duckdns:latest` | T1 SIGSEGV; T2 SIGSEGV | Python wheel tagged armv7l (cp314-cp314-musllinux_1_2_armv7l) | build these packages from source on arm/v6 (PIP_NO_BINARY), or build on the device |
| 19 | `certbot/dns-digitalocean:latest` | T1 SIGSEGV; T2 SIGSEGV | Python wheel tagged armv7l (cp314-cp314-musllinux_1_2_armv7l) | build these packages from source on arm/v6 (PIP_NO_BINARY), or build on the device |
| 20 | `a1ex4/ownfoil:latest` | T1 SIGSEGV; T2 SIGSEGV | Python wheel tagged armv7l (cp314-cp314-musllinux_1_2_armv7l) | build these packages from source on arm/v6 (PIP_NO_BINARY), or build on the device |
| 21 | `a76yyyy/qiandao:latest` | T1 SIGSEGV; T2 SIGSEGV | Python wheel tagged armv7l (cp314-cp314-musllinux_1_2_armv7l) | build these packages from source on arm/v6 (PIP_NO_BINARY), or build on the device |
| 22 | `hashicorp/vault-csi-provider:latest` | T1 SIGILL; T2 SIGILL | Go binary built with GOARM=7 | set GOARM=6 for linux/arm/v6 |
| 23 | `hashicorp/envconsul:latest` | T1 SIGILL; T2 SIGILL | Go binary built with GOARM=7 | set GOARM=6 for linux/arm/v6 |
| 24 | `hashicorppreview/boundary:latest` | T1 SIGILL; T2 SIGILL | Go binary built with GOARM=7 | set GOARM=6 for linux/arm/v6 |
| 25 | `gists/frp:latest` | T1 SIGILL; T2 SIGILL | Go binary built with GOARM=7 | set GOARM=6 for linux/arm/v6 |
| 26 | `hashicorp/boundary:latest` | T1 SIGILL; T2 SIGILL | Go binary built with GOARM=7 | set GOARM=6 for linux/arm/v6 |
| 27 | `hashicorp/terraform-mcp-server:latest` | T1 SIGILL; T2 SIGILL | Go binary built with GOARM=7 | set GOARM=6 for linux/arm/v6 |
| 28 | `hashicorp/consul-ecs:latest` | T1 SIGILL; T2 SIGILL | Go binary built with GOARM=7 | set GOARM=6 for linux/arm/v6 |
| 29 | `hashicorp/packer:latest` | T1 SIGILL; T2 SIGILL | Go binary built with GOARM=7 | set GOARM=6 for linux/arm/v6 |
| 30 | `hashicorp/consul-enterprise:latest` | T1 SIGILL; T2 SIGILL | Go binary built with GOARM=7 | set GOARM=6 for linux/arm/v6 |
| 34 | `ghcr.io/p3terx/aria2-pro:latest` | T1 exit None; T2 SIGSEGV | compiled for ARMv7 (local) | compile for ARMv6 (-march=armv6 or the distro default) |
| 64 | `nriver/trilium-cn:0.63.7` | T1 SIGILL | prebuilt Node addon (better-sqlite3) for ARMv7 | build the addon from source on arm/v6 (npm --build-from-source) |
| 65 | `ghcr.io/lpsm-dev/docker-crypto-miner:latest` | T1 exit 1; T2 SIGILL | compiled for ARMv7 (system) | compile for ARMv6 (-march=armv6 or the distro default) |
| 66 | `bonukai/mediatracker:0.2.5` | T1 SIGILL | prebuilt Node addon (better-sqlite3) for ARMv7 | build the addon from source on arm/v6 (npm --build-from-source) |

## 6. Checks done before drafting (2026-11-18)

- **Still broken today?** The 34 images rescanned at their current tags
  (read-only, `cache/disclosure/`, not committed): 32 have the same arm/v6
  image as in T11, and 2 (`uozi/nginx-ui`, `kmb32123/youtube-dl-server`) have a
  newer one that is still flagged. For the 7 tested at a pinned version, `:latest`
  was scanned too: `portainer/pause`, `nriver/trilium-cn`, and
  `bonukai/mediatracker` no longer publish `linux/arm/v6` at `:latest`
  (MediaTracker removed it in its PR #670, 2025-01-16). The other four are
  still broken at `:latest`.
- **Existing reports:** NetAlertX has open issues #1694 and #1648 for the
  exit-126 failure; a comment on #1694 replaces a new issue. No other repository
  has an open issue about this (search: armv6, arm/v6, illegal instruction, pi
  zero, armv6l).
- **Where to file:** `silkeh/alertmanager_matrix` on GitHub is a mirror; its
  home is GitLab (`gitlab.com/slxh/matrix/alertmanager_matrix`).
  `hashicorp/boundary` is archived on GitHub, so its channel is still to find.
- **Result:** 27 GitHub issues, 1 for Boundary (channel to find), 1 GitLab issue, 1 comment, and no message for
  the 3 that dropped arm/v6. Drafts: `disclosure-drafts.md`.

- 2026-11-18, in chat ("Use GitHub mirror"): alertmanager_matrix gets its issue on the GitHub mirror `silkeh/alertmanager_matrix` (issues enabled), not on GitLab; the issue notes that the project's home is on GitLab.
- 2026-11-18, in chat ("30 days after sending"): each message gives a publish date 30 days after the day it is sent (`make-drafts.py --publish-date YYYY-MM-DD`). The report names an image no earlier than that, or sooner if its maintainer replies that it is fixed or that they do not mind.
