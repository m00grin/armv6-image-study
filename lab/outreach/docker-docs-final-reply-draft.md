# Sent 2026-12-12 11:00 UTC (by the user, by hand): reply on docker/docs#26674 (to kamrullab)

Facts: PR #26675 head e931ad40a7a3 (diff checked 2026-12-12);
`goamd64-check/README.md`, "The combined line (2026-12-12)".

---

Thanks, the updated PR looks right to me.

I also built the combined line with Go 1.27.4 for each platform:

| Platform | Build | Recorded by Go |
|---|---|---|
| `amd64`, `amd64/v2`, `v3`, `v4` | ok | `GOAMD64=v1`, `v2`, `v3`, `v4` |
| `arm64`, `arm64/v8` | ok | neither variable |
| `arm/v6`, `arm/v7` | ok | `GOARM=6`, `GOARM=7` |
| `386` | ok | neither variable |

Each build only picks up its own variable, so one line works for all of them.
