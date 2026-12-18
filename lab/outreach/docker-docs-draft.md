# Sent 2026-11-19 01:55 UTC: docker/docs issue (Go cross-compilation and linux/arm/v6)

Posted as docker/docs#26674 (`sent.jsonl`). The draft notes below were
written before sending.

Final text for review (2026-11-19). Checked against docker/docs `main` at
f8d4abc33303 (the example still has no `GOARM`) and tonistiigi/xx at
b34e6596056f. Route: the "Docs issue" form (`.github/ISSUE_TEMPLATE/doc_issue.yml`;
blank issues are off), posted with `gh` in the form's layout.

**Title:** Go cross-compilation example builds ARMv7 binaries for linux/arm/v6

**Is this a docs issue?** Yes, the documentation content.

**Type of issue:** Information is incorrect

**Description**

The Go cross-compilation example in "Multi-platform builds" sets
`GOOS=${TARGETOS}` and `GOARCH=${TARGETARCH}` but not `GOARM`. The same
pattern is in "Bake targets". For `linux/arm/v7` that's fine. But when Go
cross-compiles for `arm` without `GOARM`, it defaults to `GOARM=7`
(`go help environment`: "When the Go tools are not built on an arm system
(that is, when building a cross-compiler), the default value is 7."). So anyone
who follows the example and adds `linux/arm/v6` publishes an ARMv7 binary
under the arm/v6 label, and it crashes on ARMv6 boards such as the Raspberry
Pi Zero W.

This happens in practice. In a study of `linux/arm/v6` images tested on a real
Pi Zero W, 9 unrelated projects had this Dockerfile pattern, and their arm/v6
images all crash on the board:

- https://github.com/olareg/olareg/issues/276
- https://github.com/regclient/regclient/issues/1149
- https://github.com/kjanat/chatlogger-api-go/issues/39
- https://github.com/sentriz/gonic/issues/758
- https://github.com/AlexxIT/go2rtc/issues/2698 (fixed with the change below)
- https://github.com/digitalis-io/vals-operator/issues/129
- https://github.com/bl4ko/netbox-ssot/issues/943
- https://github.com/vgist/dockerfiles/issues/52
- https://github.com/silkeh/alertmanager_matrix/issues/13

**Location:** https://docs.docker.com/build/building/multi-platform/ (also
https://docs.docker.com/build/bake/targets/)

**Suggestion**

Add the variant to the example:

```dockerfile
FROM --platform=$BUILDPLATFORM golang:alpine AS build
ARG TARGETOS
ARG TARGETARCH
ARG TARGETVARIANT
...
RUN GOOS=${TARGETOS} GOARCH=${TARGETARCH} GOARM=${TARGETVARIANT#v} go build -o server .
```

`GOARM` is only read when `GOARCH=arm`, so other platforms are unaffected. Or
mention `xx-go` from tonistiigi/xx in the main text, not only in the tip: it
already maps `TARGETVARIANT` `v6` to `GOARM=6`.
