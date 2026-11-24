# Draft reply: certbot/certbot discussion #10831 (to wgreenberg, 2026-11-24 18:08 UTC)

Not posted. Facts checked 2026-11-24: `certbot/dns-digitalocean:latest` arm/v6
is still `sha256:8d94a17c…` (scan 19:24 UTC, 4 incompatible files: `uv`, `uvx`,
`charset_normalizer/cd` and `md`); `tools/docker/Dockerfile` and
`tools/pip_install.py` on `main` (pip installs `pip setuptools wheel uv`, then
`uv pip install` installs everything else); uv docs for `UV_NO_BINARY_PACKAGE`.
The uv fix below is not tested.

---

Thanks! It's an independent study of images published for `linux/arm/v6`: how many contain code an ARMv6 CPU (Pi Zero, Zero W, Pi 1) can't run, and why. The data and code will be public when it's published on 2026-12-18.

On charset-normalizer: I don't think it's a bug in that package. Its `musllinux_1_2_armv7l` wheel is correct for ARMv7, and it's labeled that way. The problem is that the arm/v6 build picks it. The build runs under QEMU's default CPU, which reports `armv7l`, so the installer treats the arm/v6 build as ARMv7 and takes any `armv7l` wheel. I've reported that part to BuildKit (https://github.com/moby/buildkit/issues/7447). Until that changes, the fix has to go in each image's build.

A correction to my first post: your build installs with `uv pip install` (`tools/pip_install.py`), not pip, so the `PIP_NO_BINARY` line I suggested isn't the right setting here. uv's equivalent is `UV_NO_BINARY_PACKAGE`, a space-separated list. Something like this, in the RUN that calls `pip_install.py` (that step already installs gcc and musl-dev):

```dockerfile
ARG TARGETVARIANT
RUN ... \
    && if [ "$TARGETVARIANT" = "v6" ]; then export UV_NO_BINARY_PACKAGE=charset-normalizer; fi \
    && CARGO_LOG=trace CARGO_TERM_VERBOSE=true python tools/pip_install.py ...
```

I haven't built this for certbot. infinityofspace/certbot_dns_duckdns made the pip version of the same change (https://github.com/infinityofspace/certbot_dns_duckdns/issues/224). Its v1.10.0 image starts and imports `charset_normalizer.cd` on the Zero W in 5 of 5 runs; before, both segfaulted. `uv` and `uvx` themselves are ARMv7 binaries in the arm/v6 image; as far as I can see they're only used while building (both stages), so they won't run on the board, but certbot shouldn't need them. I'm happy to build and test either change on the board if that helps.
