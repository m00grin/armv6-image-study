# Sent 2026-11-29 19:50 UTC (by the user): reply on docker/docs#26674 (to sudo-bmitch and kamrullab)

As posted (the user changed the opening, "One catch" to "One thing"). Facts: `lab/outreach/goamd64-check/` (go1.27.4, local image). Older
Go versions not tested.

---

One thing with `GOAMD64=${TARGETVARIANT#v}`: `GOAMD64` takes the `v`, unlike `GOARM`. I checked with Go 1.27.4: `GOAMD64=2` builds without any error and `go version -m` records `GOAMD64=2`, but the code is v1. A function using `bits.OnesCount64` still has the runtime POPCNT check, which `GOAMD64=v2` removes. So it would need to be `GOAMD64=${TARGETVARIANT}`.

Setting both in one line looks safe: an `arm/v6` build with `GOAMD64=v6` and an `amd64/v2` build with `GOARM=2` both built fine, and Go ignored the variable for the other architecture.
