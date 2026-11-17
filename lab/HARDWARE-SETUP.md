# Test hardware setup

How to rebuild the hardware used for validation. Follow it the same way for every
board so the only difference between boards is the CPU. What actually happened on
each setup, including problems, is in the [lab notebook](NOTEBOOK.md).

## Boards

| Board | CPU | Architecture | Role |
|---|---|---|---|
| Raspberry Pi Zero W | BCM2835, ARM1176JZF-S | ARMv6KZ + VFPv2 | Test target: ARMv7 code should crash |
| Raspberry Pi Zero 2 W | BCM2710A1, Cortex-A53 | ARMv8, running 32-bit | Positive control: everything should run |

Both run the same 32-bit OS. The Zero 2 W could run 64-bit, but a Zero W owner
can't, so the control uses 32-bit too.

## 1. Flash the SD card

- **Raspberry Pi Imager 2.0 or newer.** Imager 1.8.x (still shipped by some
  distributions) writes first-boot settings in a format Trixie-based Raspberry Pi
  OS ignores, so the board boots with no Wi-Fi, user, or SSH. Get the current
  version from https://www.raspberrypi.com/software/.
- **OS:** Raspberry Pi OS Lite (32-bit), the Trixie release (2026-10-06 was used).
  Not the "Legacy" (Bookworm) option.
- **Customisation:**
  - Hostname: `zerow` or `zero2w`
  - User: any name; keep it the same on every board
  - Wi-Fi: a **2.4 GHz** network (Pi Zero boards have no 5 GHz radio); country set to where the board is used.
    The router must allow WPA2 (WPA2 or WPA2/WPA3 mixed mode).
  - Time zone and keyboard: the operator's own (they do not affect results)
  - SSH: on, public-key authentication only, with the workstation's
    public key
  - Raspberry Pi Connect: off. Telemetry: off.
- Power supply: at least 2.5 A.

## 2. First boot

Allow 3 to 5 minutes. The board may answer ping before SSH is ready; "Connection
refused" in the first minute is normal. Then, from the workstation:

```bash
ssh -o StrictHostKeyChecking=accept-new <user>@<board> 'hostname; uname -m; grep -m1 Model /proc/cpuinfo; head -2 /etc/os-release; free -h | head -2; df -h / | tail -1'
```

Record the output in the notebook. Expected `uname -m`: `armv6l` on the Zero W,
`armv7l` on the Zero 2 W.

## 3. Update and reboot

Bring the board fully up to date once, then reboot:

```bash
ssh -t <user>@<board> 'sudo apt-get update && sudo apt-get full-upgrade -y && sudo reboot'
```

## 4. Install Docker

Raspberry Pi OS's own `docker.io` package. It is expected to run on ARMv6, since
the 32-bit Raspberry Pi OS repository is built for ARMv6; this is confirmed only
once it runs on the Zero W. `sudo` asks for the user's password, so this runs in
an interactive session (`-t`), with the output kept:

```bash
ssh -t <user>@<board> 'sudo apt-get install -y docker.io && sudo usermod -aG docker <user>' 2>&1 | tee -a lab/<board>/<date>-install-docker.log
```

Log out and back in (or reboot) so the group change applies, then check that
Docker runs without `sudo`:

```bash
ssh <user>@<board> 'docker version --format "{{.Server.Version}} {{.Server.Arch}}"'
```

## 5. Record the baseline

```bash
ssh <user>@<board> 'sh -s' < lab/inventory.sh > lab/<board>/<date>-baseline.txt
```

[`inventory.sh`](inventory.sh) is read-only and records CPU features, kernel,
firmware, OS image build, Docker, containerd, runc, and every installed package. It
leaves out addresses, user names, and serial numbers.

After the baseline, the board is **frozen**: no updates until testing is finished.
If an update is unavoidable, record why in the notebook and take a new baseline
before running more tests.

## 6. Run tests

Every test pins the exact image digest from the frozen sample and forces
`--platform linux/arm/v6`, so every board runs the image a Zero W owner would get.
Containers run with `--rm --network none` and no mounted volumes. The test script
and its output format are documented with the results.
