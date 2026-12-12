# GOAMD64 value check (2026-11-29)

For docker/docs#26674 (a suggestion to add `GOAMD64=${TARGETVARIANT#v}`).
Run in the local `golang` image (go1.27.4 linux/amd64, image ID
205c7636d74e), `--network none`, `main.go` with a `go.mod` (`module p`,
`go 1.21`), `sh check.sh`. `main.count` calls `bits.OnesCount64`; at v1 Go
guards POPCNT with a runtime check of `x86HasPOPCNT`, at v2 it emits POPCNT
directly.

| GOAMD64 | build | `go version -m` records | runtime check in `main.count` |
|---|---|---|---|
| (empty) | ok | `v1` | yes |
| `v1` | ok | `v1` | yes |
| `2` | ok, no warning | `2` | yes (v1 code) |
| `v2` | ok | `v2` | no |

Also built without error: `GOARCH=arm GOARM=6` with `GOAMD64=6` or `v6`
(only `GOARM=6` recorded), and `GOARCH=amd64` with `GOARM=2`.

## The combined line (2026-12-12)

For docker/docs#26675 after its author changed to `GOAMD64=${TARGETVARIANT}`.
Same image, `--network none`, `CGO_ENABLED=0 GOOS=linux GOARCH=<arch>
GOARM=${TARGETVARIANT#v} GOAMD64=${TARGETVARIANT} go build`:

| GOARCH / TARGETVARIANT | build | `go version -m` records |
|---|---|---|
| amd64 / (none), v2, v3, v4 | ok | `GOAMD64=v1`, `v2`, `v3`, `v4` |
| arm64 / (none), v8 | ok | neither variable |
| arm / v6, v7 | ok | `GOARM=6`, `GOARM=7` |
| 386 / (none) | ok | `GO386=sse2` only |
