# Sent 2026-11-23 05:08 UTC (by the user): reply on infinityofspace/certbot_dns_duckdns#224

Facts from `lab/runs/2026-11-23-fixcheck-P4-1` and `responses.md`. Send only
after the user approves the exact text.

> Thanks for the fix and the release! I tested v1.10.0 on the Pi Zero W
> (arm/v6 manifest `sha256:3c4d1471989a`), 5 runs each:
>
> | Test | previous `latest` | v1.10.0 |
> |---|---|---|
> | The image's default command | SIGSEGV | runs; exits 1 with certbot's normal "doesn't know how to automatically configure the web server" message |
> | `python3 -c "import charset_normalizer.cd"` | SIGSEGV | exit 0 |
>
> A static scan of the arm/v6 image also finds no ARMv7 code anymore (before:
> the two `charset_normalizer` modules). All good on real ARMv6 hardware.
