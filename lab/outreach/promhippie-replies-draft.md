# Sent 2026-11-25 23:52 UTC (by the user): replies on promhippie/hcloud_exporter#598 and promhippie/prometheus-hcloud-sd#695

Facts from `lab/runs/2026-11-25-fixcheck-P4-3` (Zero W), `-P2-1`
(QEMU arm1176), the extension runs (2026-11-18, before), and the static scans
of 2026-11-25 16:45 UTC. Only `latest` was tested, not a release tag. Send only
after the user approves the exact text.

---

**hcloud_exporter#598**

> Thanks for the quick fix! I retried the rebuilt `latest` from Docker Hub on
> the Pi Zero W (arm/v6 manifest `sha256:e5dbf30b92e7`), 5 runs each:
>
> | Test | before (`sha256:7dd41af71ae7`) | after (`sha256:e5dbf30b92e7`) |
> |---|---|---|
> | The image's default command | SIGILL | exits 1 with "Missing required hcloud.token" (expected, no token given) |
> | `hcloud_exporter --version` | SIGILL | `hcloud_exporter version ebc3511` |
>
> A static scan of the new arm/v6 image also finds the binary is ARMv6 code
> now (before, it was ARMv7). All good on real ARMv6 hardware.

---

**prometheus-hcloud-sd#695**

> Thanks for the quick fix! I retried the rebuilt `latest` from Docker Hub on
> the Pi Zero W (arm/v6 manifest `sha256:693af7ed6d13`), 5 runs each:
>
> | Test | before (2.36.0, `sha256:cc82b51e418e`) | after (`sha256:693af7ed6d13`) |
> |---|---|---|
> | The image's default command | SIGILL | exits 1 with "Missing any credentials" (expected, none given) |
> | `prometheus-hcloud-sd --version` | SIGILL | `prometheus-hcloud-sd version e4a1fd0` |
>
> A static scan of the new arm/v6 image also finds the binary is ARMv6 code
> now (before, it was ARMv7). All good on real ARMv6 hardware.
