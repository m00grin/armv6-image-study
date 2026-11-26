# Sent 2026-11-26 00:39 UTC (by the user): reply on faucetsdn/faucet#4887 (to gizmoguy)

Facts: `lab/runs/2026-11-25-fixcheck-P2-2` (QEMU arm1176) and
`2026-11-26-fixcheck-P4-1` (Zero W), predictions committed first (c6ebd38);
image `faucet/faucet@sha256:2c3aff4a91e1…` (arm/v6, unchanged since the
report, rescanned 2026-11-25). `setup.cfg` (`fctl = faucet.fctl:main`),
`faucet/fctl.py` line 29 (`import requests`), `Dockerfile.faucet` and
`docker/install-faucet.sh` on `master` 6131a4d98b8e (pip3 via `retrycmd.sh`;
gcc and musl-dev installed for the pip steps). The Dockerfile change is not
built. Only `faucet/faucet` was run, not `faucet/gauge`.

---

Thanks for looking into it, that makes sense: the faucet daemon doesn't reach it. On the Zero W, the image's default command runs normally in all my runs.

One thing in the same image does reach it, though: `fctl`. `faucet/fctl.py` imports `requests` at the top, and `requests` imports `charset_normalizer` when it loads. On the Pi Zero W with the current `latest` (arm/v6 `sha256:2c3aff4a91e1`), 5 runs each:

| Command | Result |
|---|---|
| the image's default command (`faucet`) | runs normally |
| `fctl --help` | killed by SIGSEGV |
| `python3 -c "import requests"` | killed by SIGSEGV |

Under QEMU with an ARMv6 CPU (`QEMU_CPU=arm1176`) both are killed by SIGILL.

If it's worth fixing for `fctl`, something like this in `Dockerfile.faucet` should do it. `install-faucet.sh` already installs gcc for the pip steps, and charset-normalizer's source build is pure Python. I haven't built it:

```dockerfile
ARG TARGETVARIANT
RUN if [ "$TARGETVARIANT" = "v6" ]; then export PIP_NO_BINARY=charset-normalizer; fi \
    && ./faucet-src/docker/install-faucet.sh
```

If not, no problem. I'll describe it in the study as affecting `fctl` only, not the faucet daemon.
