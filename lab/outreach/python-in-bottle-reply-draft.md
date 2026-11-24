# Sent 2026-11-24 10:02 UTC (by the user): reply on Angatar/python_in_bottle#4

Facts from `lab/runs/2026-11-24-fixcheck-P4-1` and `-P4-2`, the extension run
(protocol 1.17), and the static scan in `cache/fixcheck/`. Send only after the
user approves the exact text. Only `latest` was tested, not the `gcc` tag.

> Thanks for the quick fix! I tested the rebuilt `latest` from Docker Hub on
> the Pi Zero W (arm/v6 manifest `sha256:50f95d50ea0d`, which includes your
> PR), rather than a local build of the PR commit, 5 runs each:
>
> | Test | before (`sha256:c6a4396942dd`) | after (`sha256:50f95d50ea0d`) |
> |---|---|---|
> | The image's default command | exit 0 | exit 0 |
> | `python3 -c "import charset_normalizer.cd"` | SIGSEGV | exit 0 |
> | `python3 -c "import charset_normalizer.cd; import charset_normalizer.md"` | | exit 0 |
>
> A static scan of the new arm/v6 image also finds no ARMv7 code anymore
> (before: the two compiled `charset_normalizer` modules). All good on real
> ARMv6 hardware.
