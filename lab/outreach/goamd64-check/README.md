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
