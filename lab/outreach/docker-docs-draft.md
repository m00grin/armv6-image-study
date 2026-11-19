# DRAFT, not sent: docker/docs issue (Go cross-compilation and linux/arm/v6)

Checked 2026-11-18 against docker/docs at f8d4abc33303 and tonistiigi/xx at
b34e6596056f. Sending needs the study owner's yes.

**Repository:** docker/docs
**Title:** Go cross-compilation example builds ARMv7 binaries for linux/arm/v6

> The Go cross-compilation example in
> `content/manuals/build/building/multi-platform.md` (and the one in
> `content/manuals/build/bake/targets.md`) sets `GOOS=${TARGETOS}` and
> `GOARCH=${TARGETARCH}` but not `GOARM`. For `linux/arm/v7`, the platform the
> page's example uses, that's fine. But when Go cross-compiles for `arm`
> without `GOARM`, it defaults to `GOARM=7` (`go help environment`: "When the
> Go tools are not built on an arm system (that is, when building a
> cross-compiler), the default value is 7."). So anyone who follows the
> example and adds `linux/arm/v6` to the platform list publishes an ARMv7
> binary under the arm/v6 label, which crashes on a Raspberry Pi Zero, Zero W,
> or Pi 1.
>
> This isn't hypothetical. In a study of `linux/arm/v6` images I ran on a real
> Pi Zero W, 9 unrelated projects had exactly this Dockerfile pattern, and all
> of their arm/v6 images crash on the board. (The study's issues to those
> projects: <links from sent.jsonl, to add>.)
>
> **Suggested change:** add the variant to the example:
>
> ```dockerfile
> FROM --platform=$BUILDPLATFORM golang:alpine AS build
> ARG TARGETOS
> ARG TARGETARCH
> ARG TARGETVARIANT
> ...
> RUN GOOS=${TARGETOS} GOARCH=${TARGETARCH} GOARM=${TARGETVARIANT#v} go build -o server .
> ```
>
> (`GOARM` is read only when `GOARCH=arm`, so other platforms are unaffected.)
> Or point to `xx-go` from tonistiigi/xx in the main text, not only the tip:
> it already maps `TARGETVARIANT` `v6` to `GOARM=6` (`src/xx-go`).

## Notes for sending

- Link the 9 Go issues (olareg, regclient, chatlogger-api-go, gonic, go2rtc,
  vals-operator, netbox-ssot, vgist/dockerfiles, alertmanager_matrix), so the
  claim can be checked.
- Route (checked 2026-11-19): docker/docs has blank issues off but a "Docs
  issue" form (`.github/ISSUE_TEMPLATE/doc_issue.yml`): type "Information is
  incorrect", Location the multi-platform page, Description and Suggestion as
  above. Can be posted with `gh` in that form's layout.
