# Fix verification (2026-11-18, second pass done)

Read-only: build files that mention arm/v6, `GOARM`, or platforms in each
target repository (GitHub API, default branch, read today). **Verified**: the
build files show the cause. **Changed**: the first guess in the drafts was
wrong or incomplete; the draft gets the corrected fix. **Open**: not read far
enough yet.

| Target | State | What the build files show | Fix to suggest |
|---|---|---|---|
| olareg/olareg, regclient/regclient | Open | `platforms` lists `linux/arm/v6` (`.github/workflows/docker.yml`, `build/oci-image.sh`); no `GOARM` anywhere | Read `build/Dockerfile.*.buildkit`: if the Go build cross-compiles without `GOARM`, Go's cross-compiler default is ARMv7 (to cite from `go help environment`), so pass `GOARM=${TARGETVARIANT#v}` |
| theohbrothers/docker-terraform, docker-kubectl | **Changed** | The image downloads the upstream release binary; `linux/arm/v6` maps to `hardware = 'armhf'` (`generate/functions/Generate-DownloadBinary.ps1`) | Not fixable with `GOARM` here: the upstream `linux_arm` release binary is ARMv7 (`GOARM=7`, scan). Suggest dropping `linux/arm/v6`, unless upstream publishes an ARMv6 build |
| kjanat/chatlogger-api-go | Open | Pipeline matrix includes `linux/arm/v6` | Read the build step for `GOARM` |
| 0xJacky/nginx-ui | **Changed** | Builds `GOARM` 7, 6, and 5 binaries and copies the matching one (`nginx-ui-$TARGETOS-$TARGETARCH$TARGETVARIANT`). The 127 flagged files are s6-overlay (`execline` and others): the Dockerfile maps `arm/v6` to `S6_ARCH="arm"` | Use s6-overlay's ARMv6 build for `arm/v6` (to confirm its name in s6-overlay's README) |
| sentriz/gonic, AlexxIT/go2rtc | Open | `platforms` includes `linux/arm/v6`; go2rtc's own release scripts build a separate `GOARM=6` binary, but the image's binary is `GOARM=7` | Read the Dockerfiles: likely the image build cross-compiles without `GOARM` |
| manbearwiz/youtube-dl-server | Open | `platforms` includes `linux/arm/v6`; flagged files are `musllinux_1_2_armv7l` wheels | `PIP_NO_BINARY` for the affected packages on arm/v6 (to confirm which packages) |
| storj/edge, storj/gateway-st | Open | `Makefile` builds `--platform linux/arm/v6`; a script passes `GOARM=6` for an integration image; the published binary is `GOARM=7` | Read which binary the arm32v6 image copies |
| digitalis-io/vals-operator, bl4ko/netbox-ssot | Open | `platforms` include `linux/arm/v6`; netbox-ssot's `.goreleaser.yaml` has a `goarm:` list | Read the Dockerfile and the goreleaser `goarm` values |
| netalertx/NetAlertX | Verified | `platforms` include `linux/arm/v6` in all three workflows | As in the drafted comment |
| msroest/sabnzbd_exporter | Open | CircleCI builds `linux/arm/v6`; armv7l wheels | `PIP_NO_BINARY` (packages to confirm) |
| infinityofspace/certbot_dns_duckdns, certbot/certbot | Open | Both build `linux/arm/v6`; certbot's image ships `uv` and armv7l wheels | Packages to confirm; for `uv`, an ARMv6 build or leaving it out on arm/v6 |
| a1ex4/ownfoil | Open | The Dockerfile special-cases `linux/arm/v6` and `linux/arm/v7` (lines 6 and 12), but armv7l wheels are still installed | Read those lines |
| qd-today/qd | Open | `plan.py` builds `arm/v6` from its "lite" line | Read the lite Dockerfile |
| HashiCorp (7 repositories) | **Changed** | Product repositories have no arm/v6 build files; the images copy the release binaries. `hashicorp/consul`'s own `build-distros.yml` builds `GOARM=6` for armhf, but the published image binary is `GOARM=7`. `hashicorp/consul-ecs` PR #26 (2021): "dockerfile download arm instead of armv6 binary" | One message, not seven: the release images for `linux/arm/v6` carry the `GOARM=7` `linux_arm` binary. Channel to find (an issue on the most relevant product repository, or HashiCorp's community forum) |
| vgist/dockerfiles (gists/frp) | Open | `frp.yml` builds `linux/arm/v6` | Read `frp/Dockerfile`: likely downloads the upstream frp `linux_arm` release |
| P3TERX/Aria2-Pro-Docker | Open | Builds `linux/arm/v6`; `aria2c` is a C binary built for ARMv7 | Read how `aria2c` gets in (likely a prebuilt static binary) |
| lpsm-dev/docker-crypto-miner | Open | Builds `linux/arm/v6`; `xmrig` from Alpine (system) | Probably Alpine's own armhf `xmrig` package is built for ARMv7: may be an Alpine packaging issue, not this repository's |
| GitLab: alertmanager_matrix | Open | GitHub mirror has a `Dockerfile` and `.gitlab-ci.yml`; nothing names arm/v6 | Read `.gitlab-ci.yml` |

## Notes

- kubesolo (portainer/pause, not messaged): its `scripts/get.sh` already says
  "KubeSolo requires ARMv7 or newer; ARMv6 boards are not supported", and its
  `:latest` no longer has `linux/arm/v6`.
- MediaTracker (not messaged): PR #670 removed the arm builds.

## Second pass (Dockerfiles and build scripts read)

Every target's fix is now based on its own build files; the drafts quote them
(`lab/outreach/make-drafts.py`, `FIXES`). Facts checked against their sources:

- **Go cross-compiling defaults to `GOARM=7`:** `go help environment`
  (`src/cmd/go/internal/help/helpdoc.go`, golang/go at 8931a196a1ea): "When the
  Go tools are not built on an arm system (that is, when building a
  cross-compiler), the default value is 7." So a `FROM --platform=$BUILDPLATFORM
  golang` stage with `GOARCH=${TARGETARCH}` and no `GOARM` builds ARMv7 for
  `linux/arm/v6`. Seen in olareg, regclient, chatlogger-api-go, gonic, go2rtc,
  vals-operator, vgist/dockerfiles (frp), and alertmanager_matrix.
- **s6-overlay:** its README maps `arm/v6` to the `armhf` build ("Raspberry
  Pi 1") and `arm/v7` to `arm`; nginx-ui uses `arm` for `arm/v6`.
- **xmrig:** `cmake/cpu.cmake` sets `ARM_TARGET 7` when
  `CMAKE_SYSTEM_PROCESSOR` matches `armv7l` (what QEMU's default CPU reports),
  and `cmake/flags.cmake` then adds `-march=armv7-a -mfpu=neon`. ARM flags are
  added only when `ARM_TARGET` is greater than 6.
- **aria2 (P3TERX):** `aria2-install.sh` in P3TERX/Aria2-Pro-Core maps every
  `arm*` architecture to the `armhf` static build, cross-built with
  `arm-linux-gnueabihf`; the scan shows that binary is ARMv7.
- **Python wheels:** the affected distributions per image are named from the
  scan's `dist` field (charset-normalizer in all seven; aiohttp and its family
  in two; uv in certbot's image).

Still marked **to verify** in the drafts: which pipeline builds storj's
published arm32v6 binaries (their scripts pass `GOARM=6`, the published binary
is `GOARM=7`), which goreleaser build netbox-ssot's arm/v6 image copies, the
NetAlertX capability fix, and HashiCorp's channel.
