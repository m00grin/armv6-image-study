# Disclosure responses (sent 2026-11-18; publish date 2026-12-18)

One line per response, from the maintainers' own words and commits. "Fixed"
is confirmed only by rescanning the published image (column 5), not by the
reply alone.

| Repository | Who, when (UTC) | What they did | Change | Published image rescanned |
|---|---|---|---|---|
| AlexxIT/go2rtc #2698 | owner, 2026-11-18 20:28 ("Fixed in master version"); issue labeled `bug`, left open | Fixed as suggested | Commit 9c63677 (20:19): `ARG TARGETVARIANT` and `GOARM="${TARGETVARIANT#v}"` in `docker/Dockerfile`; also `linux/arm64/v8` to `linux/arm64` in the workflow | not yet |
| msroest/sabnzbd_exporter #35 | owner, 2026-11-18 19:54; closed as completed | Dropped `linux/arm/v6` | PR #36 (merged 19:58): removes `linux/arm/v6` from the `docker buildx build` line. Owner: an earlier PR (#12) meant to remove v6 support but "missed removing the v6 tagging" | not yet |
| storj/gateway-st #112 | storj-gerrit bot, 2026-11-18 22:49 (change linked to the issue); issue still open | Fix proposed, in review | Gerrit change 24087, "scripts: build the arm binary for ARMv6": adds `GOARM=6` to the `go build` line in `scripts/build_linux.sh`. Not merged when checked | not yet |
