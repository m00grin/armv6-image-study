# Disclosure responses (sent 2026-11-18; publish date 2026-12-18)

One line per response, from the maintainers' own words and commits. "Fixed"
is confirmed only by rescanning the published image (column 5), not by the
reply alone.

## Retest when released

Fixes that are in the code but not yet in a published image. For each: wait
for a new image, scan it (static), then run it on the Zero W (board run needs
the user's yes each time), record it in column 5, and post the result to the
issue only after the user approves the text. Drops need only a platform check.

| Project | Watch | Fixed in | Asked for a test? | Check |
|---|---|---|---|---|
| go2rtc #2698 | `alexxit/go2rtc:latest` (next release; `:master` already checked on the board) | 9c63677 | no | scan, board |
| storj/gateway-st #112 | `storjlabs/gateway:latest` | 2273465 | no | scan, board |
| storj/edge #610 | `storjlabs/linksharing:latest` (reported); `authservice` and `gateway-mt` use the same build script | fdadad8 | no | scan, board for linksharing; scan the other two |
| sabnzbd_exporter #35 | `msroest/sabnzbd_exporter:latest` | PR #36 (drop) | no | platforms: no arm/v6 |
| docker/docs #26674 | PR docker/docs#26675 | not merged | no | note the merge |
| libwebp 587464232 | a libwebp release with 129bfbabbeab, then Debian #1154426 | 129bfbabbeab | no | note the release (fix tested on the board: T13) |
| NetAlertX #1694 (thread moved from #1648) | a reply, or build changes for arm/v6 | not fixed (checked 2026-11-23) | no; we offered a board test | 2026-12-02: if still silent, the user decides on a short follow-up offering a PR |

Everything else (the 17 with no reply) is rescanned with all 24 on 2026-12-18.

## Responses

| Repository | Who, when (UTC) | What they did | Change | Published image rescanned |
|---|---|---|---|---|
| AlexxIT/go2rtc #2698 | owner, 2026-11-18 20:28 ("Fixed in master version"); issue labeled `bug`, left open | Fixed as suggested | Commit 9c63677 (20:19): `ARG TARGETVARIANT` and `GOARM="${TARGETVARIANT#v}"` in `docker/Dockerfile`; also `linux/arm64/v8` to `linux/arm64` in the workflow | Static, 2026-11-19 01:17: `:master` (arm/v6 `sha256:ba88994470d8`, built 20:22) has `go2rtc` with `GOARM=6` and `vcs.revision` 9c63677, no longer flagged. Still flagged: 4 Alpine system libraries (libdav1d, libtheora x3), the same as before and not part of this report. `:latest` is unchanged until a release. Board, 2026-11-19 05:00 (`2026-11-19-fixcheck-P4-1`): T1 running 5/5, `go2rtc --version` exit 0 5/5, no CPU fault; board result posted to the issue 2026-11-19 06:02 |
| msroest/sabnzbd_exporter #35 | owner, 2026-11-18 19:54; closed as completed | Dropped `linux/arm/v6` | PR #36 (merged 19:58): removes `linux/arm/v6` from the `docker buildx build` line. Owner: an earlier PR (#12) meant to remove v6 support but "missed removing the v6 tagging" | not yet |
| storj/gateway-st #112 | storjBuildBot closed it 2026-11-18 23:11 on merge | Fixed as suggested | Commit 2273465 (Gerrit 24087): `GOARM=6` on the `go build` line in `scripts/build_linux.sh` | not yet |
| storj/edge #610 | storjBuildBot closed it 2026-11-18 23:31 on merge | Fixed as suggested | Commit fdadad8: `GOARM=6` on the `go build` line in `scripts/build_components_linux.sh` | not yet |
| digitalis-io/vals-operator #129 | maintainer opened PR #130, 2026-11-18 20:34; approved by two maintainers 2026-11-19 16:09 and 16:29; merged by the author 18:14, issue closed as completed 18:14 | Dropped `linux/arm/v6` | PR #130 (merge e96411bee00f): removes `linux/arm/v6` from the `platforms` line of `.github/workflows/release.yml` | 2026-11-19 18:40: release v0.13.0 (18:25); `ghcr.io/digitalis-io/vals-operator:latest` = `v0.13.0`, index `sha256:cf1f8f2d6e17`, platforms linux/amd64 and linux/arm64 only (v0.12.0's workflow had amd64, arm/v6, arm64) |
| 0xJacky/nginx-ui #2130 | owner, 2026-11-19 01:55 (reproduced it under QEMU arm1176; asked for a board run); PR merged and issue closed 03:23; v3.0.6 released 04:33, owner asked again at 05:08 | Fixed as suggested | PR #2131: `arm/v6` maps to s6-overlay `armhf` instead of `arm`. `arm/v5` still maps to `arm` (not in our report) | Static, 2026-11-19 05:20: v3.0.6 = `latest` (arm/v6 `sha256:2827a4000fa3`), the 127 s6-overlay files no longer flagged; 3 Debian system libraries still flagged, as before. Board, 2026-11-19 05:53 (`2026-11-19-fixcheck-P4-2`): no CPU fault; normal start (no `--init`) running at 60 s; board result posted to the issue 2026-11-19 06:02 |
| infinityofspace/certbot_dns_duckdns #224 | owner, 2026-11-20 20:22 (labeled `bug` 19:03, closed as completed 20:37); fix to ship in v1.10.0 "before December 18"; asked for a board test of the new image | Fixed as suggested | Commit fe97de263ad0 (19:55): `ARG TARGETARCH`/`TARGETVARIANT` and `PIP_NO_BINARY=charset-normalizer` on arm/v6 for both `pip install` steps in `Dockerfile`; both flagged files (`charset_normalizer/cd` and `md`) come from that package | Static, 2026-11-23 04:55: v1.10.0 (released 2026-11-22 19:55) = `latest` on GHCR (index `sha256:55762984937a`, arm/v6 `sha256:3c4d1471989a`) and Docker Hub: `clean`, 117 compatible ELF files, 0 incompatible (before: 2, both `charset_normalizer`), 1 mixed (musl's loader, as before). Board, 2026-11-23 05:05 (`2026-11-23-fixcheck-P4-1`, predictions from `2026-11-23-fixcheck-P2-1` written first): T1 exit 1 5/5 (certbot's normal "doesn't know how to automatically configure the web server" message), T2 `import charset_normalizer.cd` exit 0 5/5, no CPU fault; **prediction met** (before the fix: SIGSEGV in both); board result posted to the issue by the user 2026-11-23 05:08 |
| certbot/certbot discussion #10831 | 2026-11-21 01:17: a reply from a user who is not a maintainer (author association NONE): CI advice (test the final arm/v6 image under QEMU `arm1176`, import `charset_normalizer.cd`, run `uv --version`, build the v6 leg without cached wheels). 2026-11-24 18:08: a collaborator (author association COLLABORATOR) asked what the study is for and whether the crash should be filed with charset-normalizer. Found while answering: certbot installs with `uv pip install` (`tools/pip_install.py`), so the post's `PIP_NO_BINARY` suggestion does not apply; corrected in `certbot-reply-draft.md` (`UV_NO_BINARY_PACKAGE`, not tested); posted by the user 2026-11-24 21:02:43 UTC as a reply under the collaborator's comment (also says the study began with ph-intercept 1.5.4) | Nothing yet | none | Static, 2026-11-24 19:24: arm/v6 unchanged (`sha256:8d94a17c…`), 4 incompatible as before |

## Upstream reports (sent 2026-11-19)

| Where | Report | Response |
|---|---|---|
| libwebp upstream | issues.webmproject.org 587464232 | triaged 2026-11-19 03:21 by a Google maintainer (Assigned, Bug, P2, S2). **Fixed** 2026-11-20 22:20: commit 129bfbabbeab by the assignee, "Enable runtime NEON detection in CMake when -mfpu=neon is needed" (`Bug: 587464232`): `cmake/cpu.cmake` defines `WEBP_HAVE_NEON_RTCD` on Linux when NEON needs `-mfpu=neon`, as the report suggested, and turns NEON off with a warning elsewhere; issue marked Fixed. On `main` only; newest tag still v1.6.0 (checked 2026-11-21 01:05). **Tested 2026-11-21 (T13, protocol 1.20):** built with CMake in Raspberry Pi OS Trixie, the fix decodes W1 and W2 on the Zero W 10 of 10 (the parent commit: SIGILL 10 of 10) and still uses NEON on the Zero 2 W (`lab/webp/results-1.20.md`); posted to the issue by the user 2026-11-21 01:20 (comment #4, the approved draft) |
| Raspberry Pi OS | raspberrypi/trixie-feedback#122 | none yet |
| Debian | #1154426 (follow-up with the file names Gmail had turned into links, sent by hand) | auto-acknowledged |
| Docker docs | docker/docs#26674 | PR docker/docs#26675 opened 2026-11-19 04:20 by an outside contributor (author association NONE), "Fixes #26674": adds `ARG TARGETVARIANT` and `GOARM=${TARGETVARIANT#v}` to the Go examples in `build/building/multi-platform.md` and `build/bake/targets.md`, as the issue suggested; label `area/build`, review requested from a docs maintainer, CI passing, not merged (checked 2026-11-20 10:05). The pattern builds with Go 1.27.4 for amd64, arm64, arm64/v8, arm/v6 (`GOARM` 6), arm/v7 (7), and 386 (checked 2026-11-20 in an offline container; not a protocol run) |
| BuildKit | moby/buildkit#7447 (sent 2026-11-19 10:23; tested patch, protocol 1.19) | none yet |
| binfmt | tonistiigi/binfmt#372 (sent 2026-11-19 10:23; QEMU CBZ/IT fix, two routes) | none yet |

## Second round (posted 2026-11-24 by the user)

Images the extension (protocol 1.17) confirmed after the first round; plan
and texts in `disclosure-ext-drafts.md`.

| Repository | Issue | Images |
|---|---|---|
| promhippie/prometheus-hcloud-sd | #695 | prometheus-hcloud-sd:2.36.0. Owner (tboerger) fixed it 2026-11-25: commit e4a1fd0 passes `GOARM=${TARGETVARIANT#v}` to the build (the suggested fix), `latest` rebuilt (run 45620358436), issue closed 13:14 UTC; the fix will be in the next release ("monday", 2026-11-30). Static scan of the rebuilt `prometheus-hcloud-sd:latest` 2026-11-25 16:45 UTC: arm/v6 `sha256:693af7ed6d13…`, **clean** (0 incompatible, 1 mixed: musl's loader; before 1 incompatible, the binary). P2 check passed 2026-11-25 (`2026-11-25-fixcheck-P2-1`, T1 exit 1 and T2 exit 0, 5/5, prediction met); **Zero W check passed 2026-11-25** (`2026-11-25-fixcheck-P4-3`): T1 exit 1 (missing credentials, the program's own message) and T2 exit 0 (prints its version), 5/5 each, no CPU fault; prediction met. Reply with the board result posted by the user 2026-11-25 23:52 UTC (identical to the draft) |
| promhippie/hcloud_exporter | #598 | hcloud-exporter:latest. Owner (tboerger) fixed it 2026-11-25: commit ebc3511 passes `GOARM=${TARGETVARIANT#v}` to the build (the suggested fix), `latest` rebuilt (run 45620307620), issue closed 13:14 UTC; the fix will be in the next release ("monday", 2026-11-30). Static scan of the rebuilt `hcloud-exporter:latest` 2026-11-25 16:45 UTC: arm/v6 `sha256:e5dbf30b92e7…`, **clean** (0 incompatible, 1 mixed: musl's loader; before 1 incompatible, the binary). P2 check passed 2026-11-25 (`2026-11-25-fixcheck-P2-1`, T1 exit 1 and T2 exit 0, 5/5, prediction met); **Zero W check passed 2026-11-25** (`2026-11-25-fixcheck-P4-3`): T1 exit 1 (missing credentials, the program's own message) and T2 exit 0 (prints its version), 5/5 each, no CPU fault; prediction met. Reply with the board result posted by the user 2026-11-25 23:52 UTC (identical to the draft) |
| iyear/tdl | #1429 | ghcr.io/iyear/tdl:latest |
| sentriz/wrtag | #263 | ghcr.io/sentriz/wrtag:latest |
| garethgeorge/backrest | #1450 | backrest:latest (rclone) |
| niccokunzmann/open-web-calendar | #1277 | open-web-calendar:latest. Owner replied 2026-11-24 12:25 UTC: first report of this, keeps arm/v6 on purpose (likes supporting old architectures), invites a PR for the fix; "the easiest solution is good enough". `latest` unchanged (index `sha256:c01a3411…`); all 7 flagged files are lxml modules. PR: niccokunzmann/open-web-calendar#1279, opened by the user 2026-11-24 20:54 UTC from `m00grin:fix-arm-v6` (d0626be477c7, the tested 1.22 change plus a changelog line; `lab/owc/results-1.22.md`). CI: all tests and the docs build pass; `ruff` fails as on `master`. No reply yet |
| Angatar/python_in_bottle | #4 | d3fk/python_in_bottle:latest. **Fixed** by the owner 2026-11-24: reproduced under QEMU arm1176 (08:15), PR #5 merged 08:23 (`PIP_NO_BINARY` charset-normalizer on ARMv6, commit 23c821ffeaed) and #6 for the `gcc` tag; `latest` rebuilt 08:37, arm/v6 `sha256:50f95d50f…`; owner asks for a hardware test. **Board check passed 2026-11-24** (`lab/runs/2026-11-24-fixcheck-P4-1`): T1 exit 0 5/5, T2 exit 0 5/5, prediction met; static scan clean. The owner's suggested check (`cd` and `md` imported) on the published image, `-P4-2`: exit 0 5/5, prediction met. Reply with the board result posted by the user 2026-11-24 10:02 UTC (identical to the approved draft); removed from the retest list |
| faucetsdn/faucet | #4887 | faucet/faucet:latest, faucet/gauge:latest. Closed 2026-11-25 21:05 UTC by gizmoguy (member): `charset_normalizer` comes via `requests` from an optional `oslo.config` feature faucet doesn't use, so not reachable when faucet runs as intended. Image unchanged. Our check (`2026-11-25-fixcheck-P2-2`, `2026-11-26-fixcheck-P4-1`, prediction met): the daemon runs, but faucet's own `fctl` (imports `requests`) is killed by SIGSEGV on the Zero W 5/5. Reply posted by the user 2026-11-26 00:39 UTC (identical to the draft) |
| swarmpit/installer | #15 | swarmpit/install:1.9 |
