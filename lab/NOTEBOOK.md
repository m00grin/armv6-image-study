# Lab notebook

A dated record of every action taken for this study: the command, the result, and
anything that went wrong. Times are UTC. Times marked "about" were reconstructed
afterward from file timestamps and the session log; all others were recorded when
the step ran. Raw output for hardware steps is in `lab/<board>/`.

Network addresses, user names, and other details of the test network are left out
on purpose. Commands show them as `<user>` and `<board>`.

The AI assistant drafted this notebook under my direction (`docs/ai-use.md`).
In its entries, "I" is often the assistant, and "the user", "the owner", and
"the study owner" mean me, Michael Ugrin.

Machines:

- **Workstation:** x86_64 (AMD Ryzen 7 5800X, 32 GB), Linux Mint 22.3 (Ubuntu
  24.04 base), kernel 7.0.0-43, Docker 29.10.0, QEMU user mode 8.2.2, Python 3.12.3.
  Baseline: [workstation/2026-11-17-baseline.txt](workstation/2026-11-17-baseline.txt).
- **zero2w:** Raspberry Pi Zero 2 W Rev 1.0, positive control (ARMv8 CPU running a
  32-bit OS), SanDisk Extreme 32 GB microSD (microSDHC, A1, U3, V30; label checked 2026-11-17; part SDSQXAF-032G-GN6MN per my purchase record), made 09/2023.
  Enclosure: iUniker aluminum passive case with thermal pads, no fan. Power so far:
  a USB 3 port on the workstation. Baseline: [zero2w/2026-11-17-baseline.txt](zero2w/2026-11-17-baseline.txt).
- **zerow:** Raspberry Pi Zero W, ARMv6 test board. Not yet set up. Will run bare,
  with no case or heatsink.

---

## 2026-11-16 (UTC)

### 22:17 to 22:35: plan, scanner, validation, pilot

- 22:17: Study folder created. Plan drafted ([PLAN.md](../PLAN.md)) and approved.
- About 22:25: Scanner v0.1.0 written (`armv6scan/`), standard library only.
- 22:30: Validation scan of `ghcr.io/m00grin/ph-intercept:1.5.4` and `:1.5.5`.
  - First result: both flagged, because Alpine's musl loader
    (`/lib/ld-musl-armhf.so.1`) is marked Thumb-2 on an ARMv6KZ baseline.
  - Decision: Thumb-2, NEON, or VFPv3 markers on an ARMv6 baseline indicate code
    chosen at run time, not proof of breakage. New verdict "mixed", not counted as
    broken. Only `Tag_CPU_arch` newer than ARMv6KZ counts as incompatible.
  - Rescan: 1.5.4 broken-on-use (MarkupSafe `_speedups`, wheel tag
    `cp314-cp314-musllinux_1_2_armv7l`, `Tag_CPU_arch=v7`); 1.5.5 clean. Matches
    the known bug and its fix.
- 22:30 to 22:32: Pilot on 12 more images ([docs/pilot.md](../docs/pilot.md)).
  certbot/certbot shows the same wheel bug; nginx:alpine `libdav1d` flagged, likely
  a false positive. Docker Hub anonymous limit measured: 100 manifest pulls per
  hour (`ratelimit-limit: 100;w=3600`); the pilot used 9.

### 22:40 to 22:58: Go support, candidate collector

- Go build info reader added: `GOARM` read from the `\xff Go buildinf:` block.
  traefik and AdGuard Home both `GOARM=6`, so compatible instead of unknown.
- Candidate collector and tag selector written. Small test: 15 of the first 40
  popular repositories had an arm/v6 tag. Many official images build arm/v6 only
  on Alpine tags, so the selector also picks the Alpine tag.
- Docker Hub search without login stops at 200 results per query
  ("pagination too large for anonymous requests").

### 23:06 to 23:40: candidate collection

- 23:06: A Docker Hub personal access token (Public Repo Read-only, 30 days) was
  created by me and stored outside the repo, readable only by me.
  With it, search pages past 200 results and the registry pull limit is 200 per
  hour (`ratelimit-limit: 200;w=3600`).
- About 23:07: `python3 -E -s -m armv6scan.candidates collect` started.
- About 23:10: GitHub collection started (`python3 -E -s -m armv6scan.github`),
  read-only, with my GitHub login.
- About 23:25: Docker Hub collection stopped after 8 HTTP 429 responses from the
  search API, which sends no reset header. Fix: reuse saved responses, exponential
  back-off up to 900 s, 3 s pause between search calls. Restarted; it reused 104
  saved responses.
- 23:36: GitHub collection done: 4,357 workflow files in 3,267 repositories; 563
  repositories with 50+ stars (not forks, not archived) naming 952 candidate
  images (637 GHCR, 303 Docker Hub, 12 Quay).

## 2026-11-17 (UTC)

### 00:00 to 00:06: emulation setup on the workstation

- 00:02: `qemu-user-static` and `binfmt-support` installed with apt. I
  also ran `docker run --privileged --rm tonistiigi/binfmt --install arm`; the
  distro QEMU stayed the registered handler (`/proc/sys/fs/binfmt_misc/qemu-arm`,
  interpreter `/usr/libexec/qemu-binfmt/arm-binfmt-P`, flags `POF`).
- About 00:05: What an arm/v6 container reports as its CPU:

  ```bash
  docker run --rm --network none --platform linux/arm/v6 alpine:latest uname -m
  docker run --rm --network none --platform linux/arm/v6 -e QEMU_CPU=arm1176 alpine:latest uname -m
  ```

  | Emulation | `uname -m` |
  |---|---|
  | Default QEMU | `armv7l` |
  | `QEMU_CPU=arm1176` | `armv6l` |

  This is the mechanism behind the ph-intercept bug: under default QEMU, pip sees
  `armv7l` and chooses armv7l wheels. Containers removed on exit; the image was
  removed afterward.

### 00:00 to 00:47: Pi Zero 2 W setup

- About 00:00: The Zero 2 W's SD card held an unrelated earlier install. Decision:
  reflash for the study.
- About 00:05: First flash with Raspberry Pi Imager **1.8.5** (Ubuntu package
  `rpi-imager 1.8.5+noembed-0ubuntu5`): Raspberry Pi OS Lite (32-bit), Trixie,
  image 2026-10-06; hostname `zero2w`, Wi-Fi, SSH with public key only. A 5 GHz
  network was first selected and corrected to 2.4 GHz before writing, since Pi
  Zero boards have no 5 GHz radio.
- About 00:15: **Failure.** The board never joined the network (no `zero2w.local`
  name, no new Raspberry Pi MAC address in a ping sweep of the local subnet).
  Likely cause: Trixie-based Raspberry Pi OS applies first-boot settings through
  cloud-init, and Imager 1.8.5 writes them in the older format, so Wi-Fi, user, and
  SSH were not applied. Not confirmed by inspecting the card.
- 00:18: Raspberry Pi Imager **2.0.12** (AppImage) downloaded from
  raspberrypi.com. Reflashed with the same choices.
- About 00:24: Board joined Wi-Fi (2.4 GHz). First SSH attempt: "Connection
  refused", still booting. Port 22 opened about 20 s later.
- 00:26: First SSH connection (`StrictHostKeyChecking=accept-new`), host key saved.
  Read-only check:

  | Check | Result |
  |---|---|
  | `hostname` | `zero2w` |
  | `uname -m` | `armv7l` |
  | Board | Raspberry Pi Zero 2 W Rev 1.0 |
  | OS | Raspbian GNU/Linux 13 (trixie) |
  | Memory | 424 MiB total, about 308 MiB available |
  | Root disk | 29 GB, 2.1 GB used |

- 00:28: Docker install attempted over a non-interactive SSH session
  ([log](zero2w/2026-11-17-install-docker.log)). **Failed before any change:**
  `sudo` on this image requires the user's password. Nothing was installed.
- About 00:30 to 00:44: I ran the install interactively
  (`sudo apt-get update && sudo apt-get install -y docker.io && sudo usermod -aG
  docker <user>`), then `sudo apt update && sudo apt upgrade`, which included a
  kernel update, then rebooted. Output of these steps was not captured; the
  resulting state is recorded in the baseline below.
- 00:44:16: Board booted on the updated kernel.
- 00:47: Baseline inventory taken with [`lab/inventory.sh`](inventory.sh)
  ([output](zero2w/2026-11-17-baseline.txt)). The first run printed the boot time
  in local time labeled as UTC; the script was fixed to compute it from
  `/proc/uptime` and rerun. Key values:

  | Item | Value |
  |---|---|
  | CPU | ARMv7 Processor rev 4 (v7l); features include `neon vfpv3 vfpv4 idiva` |
  | Kernel | `6.18.60+rpt-rpi-v7` (Raspbian `1:6.18.60-1+rpt1`, 2026-11-03) |
  | Firmware | build of 2026-09-14, `a86983925695a7e63166327d7c002d64040ed31d` |
  | OS image | Raspberry Pi reference 2026-10-06, pi-gen `291c62c1` stage2, armhf |
  | Docker | `docker.io 26.1.5+dfsg1` (linux/arm), overlay2, cgroup v2 |
  | containerd / runc | `1.7.24~ds1-6+deb13u1` / `1.1.15+ds1-2` |
  | Packages | 667 |

  From here on, zero2w is frozen: no package updates until testing is finished,
  unless recorded here with a new baseline.

### 01:20: candidate collection finished (checkpoint)

- 01:20: Docker Hub collection finished, after the restart at about 23:25 on
  2026-11-16. 2 rate-limit pauses after the restart, none fatal. Steps: 181
  Docker Official Images; 146 search queries, up to 1,000 results each; every
  repository (up to 300 each, by pull count) of the 19,963 publishers that
  appeared at least twice in search; the 1,000 most popular public Quay
  repositories.
- Result: [`data/candidates.csv`](../data/candidates.csv), 560,362 repositories.
  A repository found by several sources is listed once with all its sources.

  | Source | Repositories |
  |---|---|
  | Docker Official Images | 181 |
  | Docker Hub search | 110,906 |
  | Docker Hub publisher listings | 512,522 |
  | Quay | 1,000 |

  | Pull count (where known: 532,337) | Repositories |
  |---|---|
  | 1,000 or more | 293,246 |
  | 10,000 or more | 113,720 |
  | 100,000 or more (tier 1 cutoff) | 39,989 |
  | 1,000,000 or more | 12,405 |

  18,018 Docker Hub repositories have 100,000+ pulls and were not ruled out by
  search as having no ARM image; the selection step checks each of them.
- GitHub list ([`data/candidates-github.csv`](../data/candidates-github.csv),
  finished 23:36 on 2026-11-16): 952 images from 563 repositories.
- Raw API responses (48 MB) are kept locally in `data/raw/` and not committed yet;
  they will be reviewed before publishing.
- 01:21: Checkpoint commit. A word-list privacy check run beforehand flagged
  `data/candidates.csv`, but the commit was not gated on it. Every hit was a
  stranger's public repository name (for example `pravega/zookeeper` matching a
  host name, `pstauffer/curl` matching a time zone abbreviation), so the commit
  was clean, but the process was not.
- 01:21: Fix (commit `336e2ae`): [`tools/privacy-check.sh`](../tools/privacy-check.sh) now runs before
  every commit and refuses it if staged changes or the commit email contain any of
  my exact private values, which are kept in a file outside the repo.
  Self-test: a staged file with a private network address was refused. Full
  history rechecked with the exact values: clean. One value (an old, generic host
  name) was dropped because it matched public repository names.
- 01:22: Notebook correction: the fix above was first written as 01:30, an
  estimate. Corrected to the commit time. From here on, times come from commit
  timestamps, log files, or the clock, never estimates without "about".
- 01:22: Selection started (`python3 -E -s -m armv6scan.candidates select`), in
  the background. It checks all 561,179 candidates (Docker Hub and Quay plus the
  GitHub list); those under the 100,000-pull cutoff are skipped without an API
  call.
- 02:26 to 02:30: Baselines expanded to record everything about each machine that
  could affect results, at my request. The first zero2w baseline left out
  the SD card, which is part of the test machine.
  - [`lab/inventory.sh`](inventory.sh) now records board, full `/proc/cpuinfo`,
    clocks, throttling, temperature, voltages, firmware settings, SD card (maker,
    model code, size, date), partitions and mounts, swap, boot configuration,
    kernel command line and modules, OS release, APT sources, time sync, services,
    network drivers, emulation handlers, full Docker configuration, host Python,
    and every package. Serial numbers, CIDs, addresses, UUIDs, and the cloud-init
    instance ID are left out or masked.
  - zero2w baseline retaken at 02:28. Same boot as before (00:44:16), and the
    package list is unchanged, so this adds detail without any change to the board.
    SD card: SanDisk (`manfid 0x03`, `oemid SD`), `SN32G`, 31,902,400,512 bytes,
    made 09/2023. No throttling (`0x0`), 35 °C, ARM clock 1,000 MHz.
  - Findings worth keeping in mind for the protocol: the kernel boots with
    `cgroup_disable=memory`, so Docker cannot enforce memory limits on this board;
    dpkg lists `arm64` as a foreign architecture on this 32-bit OS.
  - New [`lab/inventory-workstation.sh`](inventory-workstation.sh) for the machine
    that runs scans and emulated tests: OS, kernel, CPU, memory, QEMU and its
    binfmt entry, Docker, test-relevant package versions, Python. Unrelated
    software, personal container and image counts, and local network settings are
    left out. Baseline taken at 02:29.
  - The workstation's Docker was upgraded to 29.10.0 at 15:58 on 2026-11-16, before
    any study step used Docker, so every emulated run so far used 29.10.0. Unlike the
    boards, the workstation is not frozen yet.
- 02:36: Related work re-checked source by source, after I found broken links.
  - Link check: 5 of 20 links failed. The IBM and York University pages for two
    papers are gone (404); pypa/warehouse moved to pypi/warehouse (404 on the old
    path); Stack Overflow and the Debian wiki block scripts (403 and a challenge
    page) and were verified another way.
  - Content check: every claim was compared with its source, not only its link.
    Corrections: moby/moby#37647 is a Pi Zero pulling the arm/v7 image, not
    specifically Raspberry Pi OS's Docker; PEP 825 is Provisional, not Draft;
    claims from search summaries that the sources do not state (Zhao et al.'s
    compressed size and tag coverage) were removed; a blog author's full name,
    inferred from a domain, was replaced with the site's own name.
  - Papers now cite DOIs from Crossref (all four resolve), with claims checked
    against their abstracts. Web sources cite access dates. Style: numbered, IEEE.
  - Public docs now use first person; tool comments address whoever runs them.
- 02:38: Workstation frozen for the rest of testing. I put these packages on hold
  (`sudo apt-mark hold docker-ce docker-ce-cli containerd.io qemu-user-static
  binfmt-support`); `apt-mark showhold` confirms all five. Versions are those in
  the workstation baseline (Docker 29.10.0, containerd.io 2.4.2, QEMU 8.2.2).
  The holds come off when testing ends.
- About 02:40: I removed zero2w's SD card to read its label: **SanDisk Extreme
  32 GB microSDHC, U3, V30, A1**, matching the card's own report and my purchase
  record. Board powered back on; booted 02:42:01.
- 02:43: Read-only check after that power cycle, comparing a fresh inventory with the
  02:28 baseline. Identical: kernel, firmware, firmware settings, boot
  configuration, OS, Docker version, and all 667 packages. Different only in live
  state: Docker had not started yet (it starts on first use; in the baseline my
  earlier `docker version` call had already started it), so its network modules
  were not loaded either; cloud-init and two short-lived services were still
  finishing boot; small changes in disk use and swap.
  - Consequence for the protocol: tests need a defined ready state (boot finished,
    Docker started) and a state snapshot at test start, so results from a fresh
    boot and a long-running board are comparable.
- 02:50: Hardware notes recorded. zero2w has been in an aluminum passive case with
  thermal pads (no fan) for all steps so far; zerow will run bare. Both boards will
  move to one wall charger, Nekmit FY-0503000 (5 V, 3.1 A total, dual USB port),
  on 2026-11-17; the change and each board's cable will be logged when it happens.
  - Update (2026-11-17, audit): not done yet. The Zero W board and the charger
    arrived on 2026-11-17 (time not recorded); the SD card and cable have not.
    The board's silkscreen reads "Raspberry Pi Zero W V1.1". A two-port USB-C
    charger with USB-C to micro-USB cables is being considered instead; the
    setup actually used is logged at the baseline.
  Until then zero2w is powered from a workstation USB 3 port (900 mA rated); no
  under-voltage has been reported (`get_throttled` 0x0 at 02:28 and after the
  02:42 boot).
- About 02:35: Selection stopped to fix a bug. Docker Hub search reports pulls as
  "995", "1.1K", "10K+", and so on; the parser read only the "10K+" form and
  treated the others as unknown, which let low-pull repositories past the 100,000
  cutoff. Fix plus tests (`tests/test_candidates.py`). The stop command also
  matched its own shell and ended it; selection progress (528,650 checked) was
  saved and nothing else was affected. Resumed at the next step.
- 02:56: Selection finished: 1,496 repositories with a `linux/arm/v6` tag, 1,819
  tags ([`data/sample.csv`](../data/sample.csv)).
- 03:01: **Tier 1 frozen** with [`armv6scan/freeze.py`](../armv6scan/freeze.py)
  (`--tier 1 --min-pulls 100000`):
  - 105 rows (94 Docker Hub repositories under 100,000 pulls, let in by the parser
    bug) moved to [`data/tier1-reserve.csv`](../data/tier1-reserve.csv) for a later
    tier.
  - 335 rows had no digest from Docker Hub's tag API; each was resolved with a
    registry HEAD request (no pull quota used). None failed.
  - Result: [`data/tier1-sample.csv`](../data/tier1-sample.csv) and the scanner
    input [`data/tier1-sample.txt`](../data/tier1-sample.txt).

  | Tier 1 | Count |
  |---|---|
  | Tags (ref@digest) | 1,714 |
  | Repositories | 1,402 |
  | Unique index digests | 1,506 |
  | Docker Hub / GHCR / Quay repositories | 1,162 / 232 / 8 |
  | Docker Official Images | 36 |
  | Repositories with 1M+ / 100M+ pulls | 494 / 66 |
  | Median pulls | 602,450 |

  Tag roles: `latest`, newest stable release, and the Alpine tag; a digest shared by
  several roles is one row.
- 03:02: Test protocol version 0.1 drafted ([PROTOCOL.md](PROTOCOL.md)) for review.
  Not approved; nothing in it has been run.
- 03:07: **Protocol 1.0 approved.** Changes from draft 0.1: T1 compares each platform
  with the positive control instead of assuming each image's normal behaviour;
  repeats set to 5 for T1 and T2, 10 more for any inconsistent test, 10 for
  benchmarks. Reasoning for the repeat counts: a SIGILL crash is deterministic, so
  repeats show consistency and give timing statistics rather than making a crash
  more likely; estimated cost of 5 repeats is about 1 hour across P1 to P4.
- 03:25: **Protocol 1.1**, before any run. Re-reading 1.0 while building the harness
  found that T2 had no time limit; set to 120 s (imports under emulation can be up
  to about 20 times slower). Also clarified that board-only readings do not apply
  to the workstation. Checked first: workstation load 0.09 on 16 threads, so the
  idle rule works as written; kernel log readable without sudo
  (`dmesg_restrict=0`).
- 03:33: Test harness written ([`lab/harness/run.py`](harness/run.py)). It records
  raw facts only (exit code, signal, stopped at the limit, wall time, full output);
  outcome labels are applied in analysis. It never removes an image that was on the
  machine before the run, and its snapshots list only its own test containers.
- Pre-flight on the workstation with `alpine:latest` (arm/v6 digest
  `sha256:24744e24...b4e3`):
  - Pull by platform-manifest digest with `--platform linux/arm/v6`: works;
    image reports arm/v6.
  - `sh -c 'kill -ILL $$'` as the container's PID 1 under default QEMU **hung**
    (stopped after more than 5 minutes; container and QEMU process removed). Linux
    shields a container's PID 1 from signals it does not handle, so the signal was
    ignored while QEMU waited to die from it.
  - With every command now under a 60 s limit: with `--init`, the same command
    exits 132 under default QEMU and under `QEMU_CPU=arm1176`; without `--init`, a
    child shell (not PID 1) exits 132; `--init` passes ordinary exit codes through
    (3 gave 3). Test image and containers removed afterward.
  - Two mistakes of mine during cleanup: a process check matched its own command
    line (fixed by matching the QEMU path from the start of the line).
    - Correction (written 2026-11-17 during an audit of this notebook): this
      says "two mistakes" but describes one. The second was not written down
      here or in the session log, so it cannot be recovered.
- 03:33: **Protocol 1.2**, before any run: every container runs with `--init`.
- Open question for the boards, not yet in the protocol: what happens when a
  container's PID 1 itself hits a real illegal instruction (many images run their
  application as PID 1).
- 03:33 to 03:42: **Run `2026-11-17-P1-1`**, P1 (workstation, default QEMU),
  protocol 1.2, 5 repeats ([data](runs/2026-11-17-P1-1/)). All 11 tests gave the
  same result in all 5 repeats.

  | Image | Test | Result (5 of 5) | Median wall time |
  |---|---|---|---|
  | C1 ph-intercept 1.5.4 | T1 | still running at 30 s | 30.0 s |
  | C1 | T2 `markupsafe._speedups` (flagged) | exit 0 | 1.5 s |
  | C2 ph-intercept 1.5.5 | T1 | still running at 30 s | 30.0 s |
  | C2 | T2 `markupsafe` | exit 0 | 1.5 s |
  | C3 certbot | T1 | exit 1: "Certbot doesn't know how to automatically configure the web server on this system" (usage) | 8.5 s |
  | C3 | T2 `uv --version` (flagged) | exit 0 | 0.5 s |
  | C3 | T2 `uvx --version` (flagged) | exit 0 | 0.5 s |
  | C3 | T2 `charset_normalizer.cd` (flagged) | exit 0 | 1.3 s |
  | C3 | T2 `charset_normalizer.md` (flagged) | exit 0 | 1.3 s |
  | C4 nginx:alpine | T1 | still running at 30 s | 30.0 s |
  | C5 alpine | T1 | exit 0 | 0.3 s |

  As expected for the platform CI uses: every flagged file runs. `uv --version`
  reports `uv 0.13.4 (armv7-unknown-linux-musleabihf)`: the binary itself says it
  was built for ARMv7. No kernel log lines matched. Pulls took 0.8 to 3.6 s;
  all five test images removed afterward. Outputs checked: no private values.
- 03:43 to 03:50: **Run `2026-11-17-P2-1`**, P2 (workstation,
  `QEMU_CPU=arm1176`, emulating the Pi Zero CPU), protocol 1.2, 5 repeats
  ([data](runs/2026-11-17-P2-1/)). All 11 tests gave the same result in all 5
  repeats.

  | Image | Test | P1 default QEMU | P2 arm1176 (5 of 5) | P2 median |
  |---|---|---|---|---|
  | C1 ph-intercept 1.5.4 | T1 startup | running | **SIGILL** (exit 132) | 10.0 s |
  | C1 | T2 `markupsafe._speedups` | exit 0 | **SIGILL** | 1.8 s |
  | C2 ph-intercept 1.5.5 | T1 startup | running | running | 30.0 s |
  | C2 | T2 `markupsafe` | exit 0 | exit 0 | 1.4 s |
  | C3 certbot | T1 startup | exit 1 (usage) | **SIGILL** | 4.8 s |
  | C3 | T2 `uv --version` | exit 0 | **SIGILL** | 0.7 s |
  | C3 | T2 `uvx --version` | exit 0 | **SIGILL** | 0.7 s |
  | C3 | T2 `charset_normalizer.cd` | exit 0 | **SIGILL** | 1.4 s |
  | C3 | T2 `charset_normalizer.md` | exit 0 | **SIGILL** | 1.4 s |
  | C4 nginx:alpine | T1 startup | running | running | 30.0 s |
  | C5 alpine | T1 startup | exit 0 | exit 0 | 0.3 s |

  Findings, pending confirmation on real hardware:
  - Every file the scanner marked incompatible crashes under the emulated ARMv6
    CPU and runs under QEMU's default CPU. Every clean image runs under both.
  - **Static "broken-on-use" understated two images.** The scanner put
    ph-intercept 1.5.4 and certbot in "broken-on-use" because their entrypoint
    binaries are fine, but both crash during startup, since the application
    imports the bad module while starting. The startup classification needs to
    follow imports, or be stated as a lower bound.
  - **The crash is silent.** Every crashed run produced 0 bytes of stdout and
    stderr; the only sign is exit code 132. Under P1 the same images print their
    normal startup messages.
  - nginx:alpine with the flagged `libdav1d` starts normally, consistent with the
    suspected false positive (the library is not used at startup; disassembly
    pending).
  - No kernel log lines matched (under QEMU the fault is handled inside QEMU, not
    by the host kernel). All test images removed afterward; outputs checked, no
    private values.
- Shortly before 04:01 (exact time not recorded): zero2w ready-state check
  before P3, all passed: system `running`,
  Docker active, no containers or images, `get_throttled` 0x0, 33.8 °C, load 0.30,
  `docker-init` present, kernel log readable. Still powered from the workstation's
  USB 3 port.
- 04:01:35: **Run `2026-11-17-P3-1`** started on zero2w. Nothing else used the
  network while it ran, so its pull timings are not skewed. (First written here as
  "about 03:56", an estimate; corrected from the run's `config.json`.)
- 04:06: **Protocol 1.3 approved:** disassembly and benchmark tools
  ([proposals/tools-1.3.md](proposals/tools-1.3.md)). Two limits recorded: stripped
  files can make `objdump` decode Thumb code as ARM, so instruction counts are
  evidence, not proof; storage benchmarks run on the boards only. Building the tools
  image needs the network, so it waits until P3 finishes.
- 04:01 to 04:16: **Run `2026-11-17-P3-1`**, P3 (zero2w, Pi Zero 2 W, ARMv8 in
  32-bit mode), protocol 1.2 for the tests, 5 repeats
  ([data](runs/2026-11-17-P3-1/)). All 11 tests gave the same result in all 5
  repeats, matching P1 and the opposite of P2:

  | Image | Test | P1 default QEMU | P2 arm1176 | P3 zero2w (5 of 5) | P3 median |
  |---|---|---|---|---|---|
  | C1 ph-intercept 1.5.4 | T1 startup | running | SIGILL | running | 30.0 s |
  | C1 | T2 `markupsafe._speedups` | exit 0 | SIGILL | exit 0 | 3.1 s |
  | C2 ph-intercept 1.5.5 | T1 startup | running | running | running | 30.0 s |
  | C2 | T2 `markupsafe` | exit 0 | exit 0 | exit 0 | 3.3 s |
  | C3 certbot | T1 startup | exit 1 (usage) | SIGILL | exit 1 (usage) | 12.4 s |
  | C3 | T2 `uv --version` | exit 0 | SIGILL | exit 0 | 2.6 s |
  | C3 | T2 `uvx --version` | exit 0 | SIGILL | exit 0 | 2.3 s |
  | C3 | T2 `charset_normalizer.cd` | exit 0 | SIGILL | exit 0 | 3.3 s |
  | C3 | T2 `charset_normalizer.md` | exit 0 | SIGILL | exit 0 | 3.4 s |
  | C4 nginx:alpine | T1 startup | running | running | running | 30.0 s |
  | C5 alpine | T1 startup | exit 0 | exit 0 | exit 0 | 2.1 s |

  - Board state: before, load 0.33, 34.3 °C, `get_throttled` 0x0, system running;
    after, load 0.52, 37.6 °C, 0x0, running. No under-voltage on the USB 3 port.
  - Pulls over Wi-Fi: 2.3 s (alpine) to 133.2 s (certbot); all five images removed.
  - Image sizes as reported by Docker differ between the board and the workstation
    for the same image (for example C1: 53.4 MB vs 83.0 MB), because the two Docker
    installations use different storage back ends. Sizes compare within a machine
    only.
  - No kernel log lines matched. Outputs checked: no private values.
- 04:17: Scanner version 0.2.0 (Go build info, pull-count parser fix) with a new
  `--wait-on-limit` option: on a Docker Hub rate limit it waits and retries the
  same image instead of stopping. Tested on two tier 1 entries pinned by digest
  (Docker Hub and GHCR); results match the pilot for the same digest.
- 04:17: **Full tier 1 scan started** in the background:
  `python3 -E -s scan.py --list data/tier1-sample.txt --out results/tier1 --cache
  cache --wait-on-limit 600`. 1,714 tags. Expected to take several hours because of
  Docker Hub's limit (200 manifest pulls per hour with my login).
- About 04:20: Tool versions checked in Alpine 3.24.4, not assumed: fio 3.41-r0 and
  sysbench 1.0.20-r5 (armhf), binutils-arm-none-eabi 2.45.1-r0 (x86_64).
- About 04:25: **Tools images built** from [`lab/tools/`](tools/):
  `armv6study-bench:1.3` (arm/v6, image ID `sha256:1ccc9789...13d1`) and
  `armv6study-disasm:1.3` (amd64, `sha256:678cb2a2...b2f296`). Package lists in
  [`bench-1.3-packages.txt`](tools/bench-1.3-packages.txt) and
  [`disasm-1.3-packages.txt`](tools/disasm-1.3-packages.txt). Saved as image
  files for archiving (not in git; SHA-256 `df0beaf2...fbd98` and
  `0221f97a...b4bd5`), since Alpine mirrors drop old package versions over time.
- Check that the benchmark tools themselves run on ARMv6: under
  `QEMU_CPU=arm1176`, fio and sysbench report their versions and complete a
  one-second workload (sysbench cpu: 448.5 events/s; fio random read/write 8 MiB:
  ok). Same under QEMU's default CPU (460.0 events/s).
- 04:20: **Disassembly of the control set** (protocol section 7) with
  [`lab/tools/disasm.py`](tools/disasm.py), files copied out of containers that
  were created but never started ([results](disasm/2026-11-17-control-set.json)).
  No file had ARM/Thumb mapping symbols, so data can decode as stray instructions;
  the two controls set the noise floor.

  | File | Instructions | MOVW/MOVT | Bit-field | Barrier | Divide | NEON | D16-D31 | Thumb-2 |
  |---|---|---|---|---|---|---|---|---|
  | control: busybox | 211,005 | 0 | 0 | 0 | 0 | 1 | 2 | 0 |
  | control: musl loader | 94,052 | 0 | 0 | 0 | 0 | 2 | 8 | 0 |
  | C1 `markupsafe._speedups` | 598 | 21 | 1 | 0 | 0 | 0 | 0 | 185 |
  | C3 `charset_normalizer.cd` | 29,396 | 223 | 83 | 0 | 0 | 0 | 0 | 7,509 |
  | C3 `charset_normalizer.md` | 53,712 | 422 | 147 | 0 | 0 | 0 | 0 | 11,734 |
  | C3 `uv` | 7,899,955 | 112,408 | 4,532 | 57,384 | 1 | 3,628 | 4,110 | 0 |
  | C3 `uvx` | 71,851 | 1,217 | 112 | 106 | 0 | 112 | 63 | 0 |
  | C4 `libdav1d` | 159,615 | 273 | 100 | 0 | 0 | 27,961 | 10,853 | 0 |

  - Controls are clean apart from a handful of stray hits: decoding noise.
  - The five C1 and C3 files contain ARMv7-only instructions far above that floor,
    consistent with their SIGILL crashes under P2.
  - libdav1d is **not settled**: mostly NEON (the pattern of assembly chosen at run
    time) but also 273 MOVW/MOVT. Without symbols, disassembly cannot tell whether
    those are reached by ordinary callers. A decode test on the Zero W (Alpine's
    own `dav1d` decoder from the same package version) would settle it; that needs
    a protocol addition and approval.
  - Cleanup: the three test images pulled for this were removed, along with the
    copied files and the Alpine index image used for version checks.
- 04:21 to 04:57: **Benchmark run `2026-11-17-bench-P3-1`** on zero2w, protocol
  1.3 settings ([`lab/harness/bench.py`](harness/bench.py),
  [data](runs/2026-11-17-bench-P3-1/)). Ready state checked first: system running,
  Docker active, no containers, images, or volumes, 0x0, 35.9 °C, load 0.01, 25 GB
  free.
  - Tools image copied with `docker save | docker load` in 7.0 s. The same image has
    two digests: Docker's containerd store on the workstation reports the manifest
    digest (`1ccc9789...13d1`), the board's overlay2 store reports the config digest
    (`77ffa506...385f0`). The harness first compared only one and would have refused
    to run; fixed before the run to accept exactly these two.
  - 70 runs, all exit 0. `get_throttled` 0x0 before every run; temperature 35.4 to
    40.8 °C. 10 repeats each:

    | Benchmark | Median | Min | Max | CV |
    |---|---|---|---|---|
    | CPU, 1 thread (sysbench, max prime 20,000) | 17.44 events/s | 17.42 | 17.44 | 0.0% |
    | CPU, 4 threads | 69.50 events/s | 69.10 | 69.67 | 0.3% |
    | Memory (1 MiB blocks, 2 GiB) | 574.5 MiB/s | 571.5 | 582.7 | 0.6% |
    | Seq write, 1 MiB, O_DIRECT | 18.09 MiB/s | 17.99 | 18.14 | 0.3% |
    | Seq read, 1 MiB, O_DIRECT | 22.00 MiB/s | 21.94 | 22.07 | 0.2% |
    | Random read, 4 KiB, QD1 | 1,465 IOPS | 1,437 | 1,495 | 1.2% |
    | Random write, 4 KiB, QD1 | 326 IOPS | 323 | 327 | 0.4% |

  - Sequential read sits at the Pi Zero SD interface's practical ceiling (about
    20 to 25 MB/s), so it measures the board, not the card. The random figures are
    at queue depth 1 through ext4, not the A1 rating's test conditions, so they are
    not a check of that rating.
  - Afterward: test volume removed; no containers left. The tools image stays on the
    board on purpose for later runs. Outputs checked: no private values.
- 07:05 to 07:09: **Prep for protocol 1.4** (decode test, workstation benchmark
  limits). Draft: [proposals/decode-1.4.md](proposals/decode-1.4.md). Nothing built
  or run.
  - Tier 1 scan check at 07:05: 728 of 1,714 images written, 11 rate-limit waits so
    far, still running. Not touched.
  - C4 facts, read without pulling the image: base `alpine-minirootfs-3.24.4-armhf`
    (config history in the scanner cache); `libdav1d 1.5.3-r0`, `musl 1.2.6-r3`
    (apk database, top layer, streamed from the registry); SHA-256 of
    `/usr/lib/libdav1d.so.7.0.0` is `293e2613...4f4b`. Blob downloads carried no
    rate-limit header, so they did not use any of the scan's pulls.
  - Alpine v3.24 package indexes (`main` and `community`, `armhf` and `x86_64`,
    from dl-cdn.alpinelinux.org) checked: `dav1d 1.5.3-r0` and `musl 1.2.6-r3` on
    armhf; `aom 3.14.1-r0` and `dav1d 1.5.3-r0` on x86_64.
  - `bench.py`: workstation runs now capped at 2 GiB memory and 512 processes per
    container, and refuse to start if available memory is under 8 GiB, load is
    over 2, or the scan is running. Guard tested: it refuses now, naming the scan
    process. These limits take effect with protocol 1.4.
- 07:09 to 07:10: **Protocol 1.4 approved** as drafted (between the draft commit at
  07:08:43 and the first 1.4 file, `Dockerfile.encode`, at 07:10:23). Approved after P1 to P3 and before any
  T3 run or workstation benchmark. [PROTOCOL.md](PROTOCOL.md) now at 1.4;
  `bench.py` records 1.4 for runs from now on.
- 07:10 to 07:13: **T3 tools built** (file times: encoder Dockerfile 07:10:23,
  final clips 07:12:22, decode image tar 07:12:53).
  - `armv6study-encode:1.4` (x86_64, same Alpine 3.24.4 base digest as the
    disassembly image, `aom 3.14.1-r0`, `dav1d 1.5.3-r0`).
  - Correction to the proposal, before any run: dav1d's "no assembly" switch is
    `--cpumask 0`; `none` is not a valid value (`dav1d --help`, both x86_64 and
    armhf builds). Proposal and protocol updated.
  - Clips: first encodes were 11 KB (`--cq-level=40`) and 23 KB (`--cq-level=16`),
    too little coded data to exercise the decoder. Added fine texture and stronger
    noise to `make-y4m.py`; final clips about 900 KB each ([lab/decode](decode/)).
    The x86_64 reference decode gives the same MD5 with and without assembly.
  - `armv6study-decode:1.4`: `FROM` C4 by digest. Build log shows
    `libdav1d.so.7.0.0: OK` against `293e2613...4f4b` before and after
    `apk add dav1d=1.5.3-r0`; the only package added is `dav1d-1.5.3-r0`
    ([package list](tools/decode-1.4-packages.txt)). Image digests: list
    `70009833...939f`, manifest `cc6e99d0...df41`, config `1a704388...2083`. Saved
    tar SHA-256 `8b613d16...97e1` (not committed; rebuilt from the Dockerfile).
  - The build pulled C4 from Docker Hub once (a few manifest requests shared with
    the scan's hourly allowance).
  - Harness: [`lab/harness/decode.py`](harness/decode.py).
  - Sanity check under emulation, same image: P1 reports `armv7l` with `neon`,
    P2 reports `armv6l` without it.
- 07:13:48 to 07:17:18: **T3 runs** (20 runs each: 2 clips x 2 modes x 5
  repeats; times from each run's `config.json`).

  | Run | Platform | Outcome | Wall time, median (min to max) |
  |---|---|---|---|
  | `2026-11-17-decode-P1-1` | default QEMU | 20 of 20 `ok` | 0.70 s (0.66 to 0.78) |
  | `2026-11-17-decode-P2-1` | QEMU arm1176 | 20 of 20 `ok` | 0.75 s (0.71 to 0.81) |
  | `2026-11-17-decode-P3-1` | zero2w | 20 of 20 `ok` | 2.91 s (2.57 to 4.53) |

  - Every MD5 matches the x86_64 reference, in both modes, for both clips.
  - P3: ready state checked first (running, 0x0, 33.2 °C, load 0.00, no containers
    or volumes). Image copied over SSH; temperature 33.8 to 35.4 °C, 0x0 before
    every run. No matching kernel log lines on any platform.
  - Under P2 there is no NEON, so auto mode runs the C code and any non-NEON
    assembly, and it still decodes correctly. That points to the 273 MOVW/MOVT not
    being on the decode paths these clips use, but P2 is emulation; P4 is the test
    that counts.
  - Wall time is mostly container start-up; these clips are too short to compare
    decoder speed between modes. T3 measures correctness, not speed.
- 07:19: **Correction.** The four entries above first went into commit `29f00ee`
  with estimated times (07:00 to 08:20), written before checking. Replaced with
  times from the run configs, commit times, and file modification times.
- **Protocol 1.5 draft and gap review** (times from file modification times and
  `date -u`; nothing run under the protocol).
  - 07:23: feasibility check for a coverage trace, outside any test batch: one P2
    decode of clip A with `QEMU_LOG=in_asm,nochain` and `QEMU_LOG_FILENAME` passed
    as environment variables. QEMU wrote 8,364 block addresses with raw bytes; the
    MD5 was still correct. Log deleted afterward. Alpine v3.24 indexes have no
    dav1d debug package; `aomenc 3.14.1` lists `--film-grain-test`.
  - 07:25:12: [proposals/decode-1.5.md](proposals/decode-1.5.md) written (clips
    C to F: film grain, 4:4:4, 12-bit; T4 coverage trace). Draft, not approved.
  - 07:26:18: tier 1 category totals recounted from 946 result files, only to size
    gaps (not results).
  - 07:26:23: [proposals/gaps-2026-11-17.md](proposals/gaps-2026-11-17.md)
    written. New finds while sizing: 42 images are bad only because of
    "wrong-arch" files (2,744 x86_64 files across 64 images), so that rule needs
    splitting into "mislabeled image" and "bundled foreign files"; "system"
    origin mixes ARMv7 distribution ports with runtime-dispatch libraries.
- 07:39:12: **Analysis plan committed** ([docs/analysis-plan.md](../docs/analysis-plan.md),
  `0131d2b`), with the tier 1 scan at 959 of 1,714 result files.
- 07:40:20: **Protocol 1.5 approved and committed** (`461e60a`): clips C to F
  for T3, T4 coverage trace, T5 instruction probes, T6 build experiment. Approved
  in chat ("Approve, start now") before any of them ran.
- **Clips C to F** (clip files copied to `lab/decode/` at 07:41:50). C: 8-bit
  with `--film-grain-test=1`; D: 10-bit with `--film-grain-test=10`; E: 8-bit
  4:4:4, `--profile=1`; F: 12-bit, `--profile=2`. Checked before use: x86_64
  references agree with and without assembly for all four; grain clips decode to
  a different MD5 with `--filmgrain 0` than with `1`, so grain is really applied
  (clip C without grain equals clip A, as expected from the same source); the
  decoded headers read `C444` for E and `C420p12` for F. Sources for A and B
  from the extended `make-y4m.py` are byte-identical to before.
  - `armv6study-decode:1.5` (tar written 07:42:11): same Dockerfile plus the new
    clips. The library check step came from the build cache of the 1.4 build;
    checked again directly in the new image: `293e2613...4f4b`, and all six clip
    hashes OK.
- **T3, six clips** (60 runs each, run configs):

  | Run | Time (UTC) | Outcome |
  |---|---|---|
  | `2026-11-17-decode-P1-2` | 07:42:16 to 07:43:02 | 60 of 60 `ok` |
  | `2026-11-17-decode-P2-2` | 07:43:02 to 07:43:50 | 60 of 60 `ok` |
  | `2026-11-17-decode-P3-2` | 07:43:59 to 07:48:55 | 60 of 60 `ok` |

  P3 ready state checked first (running, 0x0, 33.2 °C, no containers or
  volumes); 0x0 before every run, 33.8 to 37.6 °C. The superseded
  `armv6study-decode:1.4` was removed from zero2w afterward.
- **T4, coverage trace** (26 traces, 07:50:36 to 07:52:02, from each trace's
  `start_utc`). Tool: [`lab/tools/trace.py`](tools/trace.py); `disasm.py` gained
  `--all` (every address). Before writing the parser I looked at a real log
  (QEMU's `open`/`mmap2` strace lines) instead of guessing the format.
  - libdav1d, 6 clips x 2 modes x P1 and P2 (24 traces, every MD5 correct):
    under **P2, 0 ARMv7-only instructions ran in any trace**, while the library
    ran 5,143 to 5,609 blocks. Under P1 in auto mode, NEON ran (3,376 to 7,433
    listed NEON instructions per trace) and 16 to 50 of the 273 MOVW/MOVT; under
    P1 with `--cpumask 0`, again 0. Each trace covered 20 to 24% of the library's
    code segment, so most of the library never ran in any trace; that limit goes
    in the report.
  - C1, `import markupsafe._speedups`: under P2, exit 132 after one block in the
    library: SIGILL at file offset `0x4b4`, `mov.w ip, #4096` (Thumb-2), in
    `frame_dummy`, which the loader runs as soon as the library is loaded. So any
    import of the module crashes, whatever it would call next. Under P1 it ran
    (16 blocks, 9 Thumb-2 instructions). C1 was pulled from GHCR (no Docker Hub
    pulls) and removed afterward.
- **T5, instruction probes.** 18 probes built with the pinned assembler
  ([`lab/probes/`](probes/)), each disassembled and checked to contain exactly
  the intended instruction. Image tar written 07:53:17. Two tooling checks under
  P2 before the expectations were committed (`ctl-nop` exit 0, `v6t2-movw` exit
  132), not results. Expected outcomes committed at 07:53:47 (`7a11770`), before
  any recorded run.

  | Run | Time (UTC) | Result |
  |---|---|---|
  | `2026-11-17-probes-P1-1` | 07:53:53 to 07:54:20 | all 18 `ok`, 5 of 5 each |
  | `2026-11-17-probes-P2-1` | 07:54:20 to 07:55:07 | 6 controls and SWP `ok`; all 11 ARMv6T2 / ARMv7 / NEON / VFPv3 probes `crash-sigill`, 5 of 5 |
  | `2026-11-17-probes-P3-1` | 07:55:17 to 07:59:57 | all 18 `ok` |

  Every prediction held. The two open ones: SWP runs on P1 and on P3. Right after
  the P3 run, zero2w's `/proc/cpu/swp_emulation` read `Emulated SWP: 5`: exactly
  the 5 SWP runs, so on the Zero 2 W it works only because the 32-bit kernel
  (`6.18.60+rpt-rpi-v7`) emulates it.
- **Scanner 0.3.0: enrichment** ([`armv6scan/enrich.py`](../armv6scan/enrich.py),
  tests in `tests/test_enrich.py`, 17 of 17 tests pass). Adds wrong-arch classes,
  `status_v2`, base OS from `os-release`, SHA-256 of flagged files, and tool
  versions, without touching the original results.
  - First test on 4 images found a flaw in my own rule: `golang:alpine` came out
    "mislabeled" because of Go's `.syso` object files for other architectures.
    Fixed by counting only runnable ELF files (`exec`, `dyn`); recorded as a
    dated change in the analysis plan. `golang:alpine` is now clean: the early
    "57 bad files" hit was that edge case.
  - 08:02:02 to 08:03:53: enrichment of the 64 images with wrong-arch files (a
    rule test, not the analysis): 54 bundled, 10 mislabeled. The mislabeled ones
    contain almost only x86_64 (or, for one, arm64) programs, including the
    entrypoint; one has `config.architecture` amd64 under an arm/v6 index entry.
    On a Pi these would fail with "exec format error", not SIGILL. They go into
    the validation set.
- 08:04: tier 1 scan still at 959 result files (since at least 07:39), retrying
  every 600 s at 3 or 4 pulls left. A HEAD request (free) right after showed
  `ratelimit-remaining: 200;w=3600`, so the allowance came back in one step and
  the next retry should continue. T6 builds pull from Docker Hub, so they wait for
  the scan, as protocol 1.5 says.
- **Scan of zero2w's own OS** (gap review A8, approved in chat: "Yes, scan it").
  New tool [`armv6scan/scanfs.py`](../armv6scan/scanfs.py): same parser and rules
  as image layers, reading a tar stream. Self-test on the 18 probe binaries: all
  18 "incompatible", including the 6 controls, because they were all assembled
  with `-march=armv7ve`. The controls run on ARMv6 (P2), so this is the build tag
  overstating, as with libdav1d.
  - Size first (read-only `du`): `/usr` 1.9 G, `/opt` empty. `/bin`, `/lib`,
    `/sbin` are symlinks into `/usr`.
  - 2026-11-17T08:12:36Z to 08:40:54Z: `tar -cf - --one-file-system -C / usr opt`
    over SSH into `scanfs`, as my user (not root). tar exit 0, 0 error lines;
    its stderr went to a temporary file on the board, deleted afterward. Before:
    load 0.71, 36.5 °C, 0x0; after: load 0.40, 40.2 °C, 0x0.
    [Result](zero2w/2026-11-17-rootfs-scan.json).
  - 79,165 regular files, 2,102 ELF: 2,038 compatible, 8 mixed, 6 incompatible,
    38 wrong-arch, 12 unknown.
  - All 38 wrong-arch, 2 of the incompatible (MediaTek coprocessor, ARMv7E-M), and
    8 of the unknown are **firmware for other processors** under
    `/usr/lib/firmware` and `/usr/lib/raspi-firmware`. Added to the analysis plan
    as a dated rule change (firmware never counts) and to `enrich.py`, with a test
    (18 of 18 pass). The other 4 unknown are `vmlinux` in kernel header packages.
  - The 4 remaining incompatible files are all **crypto libraries**:
    `libcrypto.so.3` and `ossl-modules/legacy.so` (OpenSSL, `libssl3t64` and
    `openssl-provider-legacy` 3.5.9-1~deb13u1+rpt1, `Tag_CPU_arch=v7`),
    `libfreeblpriv3.so` (NSS, `libnss3` 2:3.110-1+deb13u5, v8-A), and
    `libgcrypt.so.20.5.0` (`libgcrypt20` 1.11.0-7+deb13u1, v8-A). These libraries
    choose their assembly at run time by CPU features, like dav1d, and the same
    OS runs on Pi Zeros. So in a corpus whose truth is known, 4 of about 2,050
    runnable CPU files are false positives of the runtime-dispatch kind.
  - Natural test for P4: `sshd-session` links `libcrypto.so.3` (checked with
    `ldd`), so every SSH login to the Zero W runs that library on ARMv6. Its
    hash is recorded here (`9d61984c...` on zero2w); compare on the Zero W.
  - Mixed (8): Abseil `randen_hwaes`, `libarmmem-v7l` (Raspberry Pi's memcpy
    library, picked per CPU through `ld.so.preload`), FFTW, libjpeg, nettle,
    sharpyuv, webp.
- **Transfer speed check** (read-only), after the OS scan. 200 MiB of zeros
  from the board's `/dev/zero` over SSH, so the SD card is not involved: default
  cipher (negotiated `chacha20-poly1305@openssh.com`) 1.09 MiB/s,
  `chacha20-poly1305` 1.06, `aes128-gcm` 1.00. The cipher makes no difference, so
  the limit is the Wi-Fi link, not encryption or the card. Link at the time:
  signal -65 dBm, rx 72.2 Mbit/s, tx 43.3 Mbit/s (nominal), about 9 Mbit/s real.
  Load stayed under 0.4; 40.8 °C, 0x0 after.
- **GHCR and Quay part of tier 1**, run in parallel with the Docker Hub scan, from
  a detached checkout of commit `682d0c2` (scanner 0.2.0, the exact code of the
  main scan), with its own cache (`cache-nonhub/`), into the same results folder.
  2026-11-17T09:00:13Z to 09:16:58Z: 274 of 274 tags, 0 errors, no rate-limit
  waits. The main scan then skipped those tags as done; at 09:29 it had 3 Docker
  Hub tags left.
- **Speed and usage tooling** (after "do everything you think is useful and
  doesn't reduce any quality"; vega stays out of it). Times are file times and
  run records.
  - 09:16:40: [`tools/status.sh`](../tools/status.sh): scan progress, Docker Hub
    allowance (free HEAD), running jobs, board state, git. Board addresses come
    from a private file outside the repo.
  - 09:16:58: [`lab/tools/notebook-entry.py`](tools/notebook-entry.py): drafts
    notebook tables from run records. Checked on a T5, a benchmark, and a T1/T2
    run.
  - Scanner 0.3.0, rate limits: when limited, it now waits with free HEAD
    requests until 20 pulls above `--min-remaining` are back, instead of a fixed
    600 s and a retry that spent one of the last pulls (why the scan sat at 3 or 4
    left). `Registry.allowance()`, tests in `tests/test_registry.py`. Not used for
    the rest of tier 1, which stays on 0.2.0.
  - 09:17:56: mirror coverage ([`lab/tools/mirror-check.py`](tools/mirror-check.py),
    seed 20261117, drawn from the result files present then): `mirror.gcr.io`
    served the identical index digest for 56 of 80 tier 1 Docker Hub tags (60
    random plus 20 official); Amazon ECR Public for 20 of 21 official images.
  - 09:18:53 (temporary tar written): compressed copy to zero2w. A saved image tar
    is already compressed inside (28.1 MB gzipped against 28.3 MB raw); both took
    11 s, 2.42 MiB/s, more than double the 1 MiB/s measured at 08:4x, so the Wi-Fi
    speed varies. No compression for copies.
  - 09:19:59: [`lab/harness/batch.py`](harness/batch.py): runs batches in order
    with the ready state enforced (waits up to 10 min for load), stops on any
    failure or early stop, prints the notebook draft. Dry run and ready checks
    tested; board addresses appear only as `<zero2w>`.
  - **Protocol 1.6** ([proposals/parallel-1.6.md](proposals/parallel-1.6.md)): up
    to 8 parallel containers for outcome-only tests on the workstation; T7,
    emulated startup sweep of every flagged image, 60 s limit, C1 and C3 as
    calibration. Harness [`lab/harness/sweep.py`](harness/sweep.py).
  - 09:21:42 to 09:27:38: **T7 tooling check** on C1 only (GHCR, no Docker Hub
    pulls), not a result; moved to `lab/runs/tooling/`. P2 `crash-sigill` 5 of 5 at
    10.27 to 10.56 s (9.96 s median when run alone in `2026-11-17-P2-1`, without
    the memory caps); P1 `running` 5 of 5. It showed a real risk: the sweep would
    have removed an image that was on the workstation before. Fixed: images already
    present are used and never removed. Its record first held the scratch folder
    path, which contains my user name; the privacy check missed it (its patterns
    had `/home/<user>`, not the `-home-<user>-` form), so the patterns now cover
    that form and the scratch folder, `sweep.py` records only paths inside the
    repo, and the record was fixed before anything was pushed.
  - Scanner 0.3.0, mirror: `--mirror mirror.gcr.io` fetches Docker Hub manifests
    and layers by digest from the mirror, hashes every manifest before use and
    every layer stream to its end before caching, and falls back to Docker Hub for
    anything missing or different ([`armv6scan/mirror.py`](../armv6scan/mirror.py),
    tests in `tests/test_mirror.py`; 25 of 25 tests pass). Live check at
    09:29:02 on `nginx:alpine` into a scratch cache: all 11 objects from the
    mirror, digests verified, Docker Hub allowance 4 before and 4 after, and the
    result identical to the tier 1 one (files, verdicts, counts, status).
- **Tier 1 scan finished.** 09:41:20: main scan (0.2.0) stopped by me while it
  waited at 4 pulls left with 3 tags to go (decided in chat: finish them through
  the verified mirror rather than wait). 2026-11-17T09:41:29Z to 10:01:07Z:
  `gobitfly/eth.store`, `aksw/jekyll-rdf`, `cmdjulian/mopy` with scanner 0.3.0,
  `--mirror mirror.gcr.io`. The mirror had all three index manifests but not every
  object: 7 of 23 objects came from it, 16 from Docker Hub, all checked against
  their digests (recorded per result in `fetched_from`). Docker Hub was at 3 pulls
  left, so the scan waited with free HEAD requests for 1,140 s until 200 were
  back, then finished. All 1,714 tags have a result. These 3 carry
  `scanner_version` 0.3.0; their parsing code is unchanged from 0.2.0.
- **The 3 `error` results**, each retried once (first results kept in
  `results/tier1-errors-first-try/`):
  - `mc303/phpipam-agent`: `RemoteDisconnected` (network). Retry at
    10:01:59 to 10:02:12 scanned it.
  - `trollin/golang:alpine`: `AttributeError` in the scanner: a file starting
    with the ELF signature but shorter than an ELF header made the parser return
    nothing, and the caller assumed a result. Fixed (such files are recorded as
    not ELF, with a note), test in `tests/test_scan_member.py`; the retry scanned
    it.
  - `webhookrelay/webhookrelay-operator:0.6.0`: `ReadError: unexpected end of
    data`, on both tries. The 3 layers are intact (digests and sizes match,
    `gzip -t` and GNU `tar -t` pass). Python's `tarfile` reads layer
    `d5a68487...` fully in random-access mode (1,317 entries) but fails in stream
    mode at entry 554. Cause: the layer is **3 gzip members back to back** (valid
    gzip), and stream mode `r|gz` stops after the first member.
- **This affects data quality beyond one image.** Tested (`tests/test_multigzip.py`):
  when the cut between gzip members falls exactly on a file header, Python's
  stream reader returns 5 of 20 entries and raises **no error**. So scanner 0.2.0
  could have silently missed files in any multi-member layer. Fixes, scanner
  0.3.0: `MultiGzip` decompresses every member itself (stream mode kept), plus a
  fallback that rereads a layer from a temporary file in random-access mode if a
  stream read still fails. 30 of 30 tests pass. 10:04:58: `webhookrelay-operator`
  rescanned with the fix: read in stream mode, no fallback needed.
- 2026-11-17T10:05:37Z: **audit of all 7,170 unique tier 1 layers** started
  ([`lab/tools/gzip-audit.py`](tools/gzip-audit.py), 60.4 GiB, 8 parallel
  downloads, digest checked for each layer, run under `systemd-inhibit` so the
  workstation cannot idle-sleep). Every image with a multi-member layer gets
  rescanned with 0.3.0. Enrichment, the T7 list, and the workstation benchmarks
  wait for it (the benchmarks need an idle machine).
- 2026-11-17T10:05:37Z to 10:16:13Z: **layer audit done**
  ([lab/audit/tier1-gzip-members.jsonl](audit/tier1-gzip-members.jsonl)). 7,170 of
  7,170 unique layers read (60.4 GiB), 0 failures, every digest correct. 7,135
  gzip layers: 7,134 with one member, **1 with three** (`d5a68487...`, only in
  `webhookrelay/webhookrelay-operator:0.6.0`, already rescanned at 10:04:58). 35
  layers are zstd or plain tar (not affected). No layer ended inside a gzip
  member. So no other tier 1 result was affected by the stream-mode limit.
- **Caches merged** before enrichment: `cache-nonhub/` (GHCR and Quay scan) copied
  into `cache/` without overwriting (306 manifests, 784 layer results, 152 configs
  new). Every file present in both was compared after the copy: 2,243 identical,
  0 different.
- 2026-11-17T10:16:41Z to 10:32:54Z: **enrichment of tier 1** (scanner 0.3.0,
  `results/tier1-enriched/`): 1,685 enriched, 29 skipped (23 single-platform, 6
  without an arm/v6 image), 0 failed. Every incompatible, wrong-arch, and mixed
  file got its SHA-256. 217 images have no `os-release` (to look at before any
  claim about base distributions). Status under the analysis plan's rules, for
  the record only, not analyzed yet: 99 broken-at-start, 442 broken-on-use, 1,144
  clean; wrong-arch: 26 mislabeled, 105 bundled.
- **T7 image list** written and committed before any T7 run
  ([lab/sweep/t7-images.csv](sweep/t7-images.csv), seed 20261117): 541 flagged,
  114 clean controls (10% of 1,144), C1 and C3 calibration; 657 images (535
  Docker Hub, 118 GHCR, 4 Quay). One repository name contains "michael"; it is a
  public Docker Hub namespace of someone else, not a personal detail.
- 2026-11-17T15:24:22Z: **proposal for protocol 1.7** committed (b653a0b,
  [proposals/intent-1.7.md](proposals/intent-1.7.md)): T8, whether each T7
  repository intended to support ARMv6 hardware (v7 sibling build, documented
  support, origin of the platform list, issue reports). Written during T7, before
  any T8 measurement. The arm fallback chain it relies on was read in
  containerd/platforms `compare.go` at commit 848e0109 before writing.
- 2026-11-17T15:42:00Z: **protocol 1.7 approved** (f3a90e4), applies from T8 on.
  T7, running under 1.6, is not affected.
- 2026-11-17T15:45:41Z: **proposal for protocol 1.8** committed (30c0a7e,
  [proposals/osimages-1.8.md](proposals/osimages-1.8.md)): T9, offline scan of
  the Bookworm and Trixie Lite images. Written before either download. Board
  tests stay on Trixie only.
- 2026-11-17T15:47:58Z: **protocol 1.8 approved** (702e641), with both downloads.
- 2026-11-17T15:48:05Z to 15:48:56Z: both Raspberry Pi OS Lite images (2026-10-06,
  Bookworm 520,503,180 bytes, Trixie 569,747,828 bytes) downloaded; both match the
  published SHA-256.
- 2026-11-17T15:49:25Z to 15:49:59Z (Bookworm) and 15:50:06Z to 15:50:46Z
  (Trixie): **T9 scan** ([results](osimages/README.md)). debugfs reported only
  ownership warnings (normal user); every path in each dpkg database was present.
  Per release, 12 flagged runnable files (4 incompatible, 8 mixed, firmware
  excluded). Disassembly and dispatch evidence collected afterward with the new
  `lab/tools/dispatch-evidence.py`.
  - 11 of 12 (Bookworm) have run-time CPU checks in the code, or are never loaded
    on ARMv6 (`libarmmem-v7l`). Same on Trixie except libwebp.
  - **libwebp 1.5.0 on Trixie has its NEON check compiled out:**
    `VP8GetCPUInfo` points to `return feature == kNEON`, checked against
    libwebp v1.5.0's source. Bookworm's 1.2.4 reads `/proc/cpuinfo`. The code
    predicts SIGILL when decoding WebP on an ARMv6 CPU under Trixie. Not yet
    observed; a run needs a protocol addition.
  - The zero2w note above (A8) called all 8 mixed files "picked per CPU" without
    checking their code. That was wrong for libwebp; corrected here.
  - Still open: the few MOVW/MOVT, bit-field, and barrier instructions in
    OpenSSL, NSS, and libgcrypt, not yet placed inside a dispatched function.
- 2026-11-17T16:02:57Z: **proposal for protocol 1.9** committed (3f4299d,
  [proposals/webp-1.9.md](proposals/webp-1.9.md)): T10, run the libwebp
  prediction on emulation, zero2w, and the Zero W, with expected outcomes written
  in. 16:03:28Z: **approved** (fa18fb1).
- T10 preparation, before any decode: both T9 root file systems imported as arm/v6
  base images; test files W1 and W2 encoded once in E-bookworm under P1 and
  committed with their hashes at 16:05:31Z (2b41610,
  [lab/webp/README.md](webp/README.md)); runner `lab/harness/webp.py` committed
  at 16:06:32Z (b52528e). While writing it I caught a half-written board loop of
  mine and rewrote it before anything ran.
- **T10, emulated (protocol 1.9).** T7 ended at 16:35:07Z; T10 started right after.
  - **`2026-11-17-webp-E-1`**, platform E, protocol 1.9, 16:35:25 to 16:36:27 UTC, 42 runs.
  
    | Test | Outcomes | Wall time, median (min to max) |
    |---|---|---|
    | T10 E-bookworm P1 w1-lossy.webp | 5 ok | 0.79 s (0.78 to 0.85) |
    | T10 E-bookworm P1 w2-lossless.webp | 5 ok | 0.79 s (0.78 to 0.81) |
    | T10 E-bookworm P2 w1-lossy.webp | 5 ok | 0.75 s (0.74 to 0.77) |
    | T10 E-bookworm P2 w2-lossless.webp | 5 ok | 0.74 s (0.74 to 0.75) |
    | T10 E-trixie P1 w1-lossy.webp | 5 ok | 0.87 s (0.86 to 0.89) |
    | T10 E-trixie P1 w2-lossless.webp | 5 ok | 0.84 s (0.82 to 0.88) |
    | T10 E-trixie P2 w1-lossy.webp | 5 crash-sigill | 1.29 s (1.28 to 1.30) |
    | T10 E-trixie P2 w2-lossless.webp | 5 crash-sigill | 1.30 s (1.26 to 1.31) |
    | T10 E-trixie P2 w1-lossy.webp force-c | 1 ok | 0.84 s (0.84 to 0.84) |
    | T10 E-trixie P2 w2-lossless.webp force-c | 1 ok | 0.84 s (0.84 to 0.84) |

  - **Every prediction held.** Bookworm (libwebp 1.2.4) decodes both files
    correctly under P1 and P2. Trixie (1.5.0) decodes correctly under P1 and
    gets SIGILL in all 10 P2 runs. With `VP8GetCPUInfo` set to NULL (C path),
    Trixie decodes both files correctly under P2.
  - Output is bit-exact everywhere it decodes. 1.2.4 and 1.5.0 give the same
    MD5s (W1 `f5d9ead2...`, W2 `48f17888...`). The lossless MD5 equals the
    source pixels' MD5 from `encode-record.json`, an independent check.
  - **T4 traces**, one per file, E-trixie under P2
    ([lab/trace/runs-webp](trace/runs-webp)). Of libwebp's 2,592 NEON and 1,881
    D16 to D31 instructions, exactly one ran in each, and QEMU's SIGILL address
    is that instruction: `vldr d16, [sp, #...]` at file offset `0x27f94` (W1)
    and `0x236f4` (W2). The Pi Zero's VFPv2 has only D0 to D15. The crash comes
    at the first such instruction after the NEON check says yes.
  - Tooling slip, fixed before recording: the first two trace runs gave the
    library as `libwebp.so.7.1.10`, but Python opens it as
    `/lib/arm-linux-gnueabihf/libwebp.so.7`, so the tool found no mapping. Both
    were removed and rerun with the opened path. The removed runs had the same
    exit code (132).
  - Still needed: P3 (zero2w) and P4 (Zero W) runs.
- **Workstation benchmarks**, written up now from their records; they ran
  10:33:10Z to 10:42:36Z, before T7 (protocol 1.4 limits; the records say 1.4 although
  1.6 was in force when they ran: nothing about benchmarks changed between 1.4
  and 1.6. `bench.py` now records the current version.)
  - P2's first attempt, right after P1, stopped before starting: "1-minute load
    average 8.04 is over 2.0". Rerun through `batch.py`, which waited from
    10:37:19Z (load 6.13) to 10:38:49Z (load 1.36, 26.2 GiB available).
  - **`2026-11-17-bench-P1-1`**, platform P1, protocol 1.4, 10:33:10 to 10:36:58 UTC, 30 runs.
  
    | Benchmark | Median | Min | Max | CV | Runs |
    |---|---|---|---|---|---|
    | cpu-1 | 20.89 events/s | 20.46 | 21.10 | 1.0% | 10 exit-0 |
    | cpu-all | 199.19 events/s | 188.03 | 201.53 | 2.1% | 10 exit-0 |
    | memory | 1,299.57 MiB/s | 1,299.16 | 1,300.63 | 0.0% | 10 exit-0 |
  
  - **`2026-11-17-bench-P2-1`**, platform P2, protocol 1.4, 10:38:49 to 10:42:36 UTC, 30 runs.
  
    | Benchmark | Median | Min | Max | CV | Runs |
    |---|---|---|---|---|---|
    | cpu-1 | 21.05 events/s | 20.71 | 21.22 | 0.6% | 10 exit-0 |
    | cpu-all | 199.70 events/s | 193.94 | 200.23 | 1.0% | 10 exit-0 |
    | memory | 1,299.78 MiB/s | 1,298.41 | 1,300.56 | 0.0% | 10 exit-0 |

  - P1 and P2 are within 1% of each other on every benchmark. QEMU's CPU model
    does not change the workstation's emulation speed.
- **T7, emulated startup sweep** (protocol 1.6), run `2026-11-17-sweep-1`,
  10:43:08Z to 16:35:07Z, 8 workers: 657 images, 5,962 runs
  ([records](runs/2026-11-17-sweep-1/README.md)).
  - Pulls: every image pulled. 449 from Docker Hub, 118 GHCR, 4 Quay, 80 from
    mirror.gcr.io (42 more were not on the mirror and came from Docker Hub), 6
    already present (not removed afterward).
  - **Calibration held.** C1 on P2: SIGILL 5/5, 10.07 s median (alone, earlier:
    9.96 s), with 9 to 10 other containers running at the same time (the median
    for all T7 runs was 10). C3 on P2: SIGILL 5/5, 4.81 s (alone: 4.79 s). On P1,
    C1 runs to the limit and C3 exits 1, as before.
  - **Clean controls (114):** no SIGILL. P1 and P2 give the same outcome for 113;
    `arm32v6/docker` errors at 21 to 57 s and once reached the limit on P2
    (timing-sensitive under load).
  - **Flagged (541):**
    | Pattern | Images |
    |---|---|
    | SIGILL in all 5 P2 runs, never on P1 | 138 |
    | same outcome on both: running at the limit | 195 |
    | same outcome on both: error | 132 |
    | same outcome on both: exit-0 | 47 |
    | same outcome on both: infra | 19 |
    | same outcome on both: crash-other | 6 |
    | P1 and P2 differ, no SIGILL | 4 |
  - The 4 differing: `alpine/crane` (see next item); `bonukai/mediatracker`
    0.2.5 and `nriver/trilium-cn` 0.63.7 segfault on P2 only (139);
    `lpsm-dev/docker-crypto-miner` exits 1 on P2 only, with its usage text.
  - **Limit of the method, found in the results:** an arm/v6 image whose
    programs are x86-64 or arm64 (wrong-arch class `mislabeled`, 26 in T7) is not
    tested by this emulation. The workstation runs x86-64 programs natively and
    hands arm64 ones to the arm64 emulator, so `QEMU_CPU=arm1176` never applies.
    `alpine/crane` and `dragoneena12/docker-openvpn` show it: on P2 the arm64
    emulator refuses the CPU name ("unable to find CPU model 'arm1176'"). On a
    Pi Zero all 26 fail with "exec format error". Their T7 outcomes are reported
    as not testable by emulation; the scanner's verdict rests on the ELF header.
  - SIGILL timing: 700 SIGILL runs, longest 40.3 s, none at or above 45 s.
  - **Privacy:** Docker copies the host's DNS address into containers even with
    `--network none`. 94 output files contained it (applications printing failed
    lookups or a `resolver` line). Redacted to `<host-dns>` before packing;
    nothing was committed with it. Every tracked file, every commit, and the 30
    compressed logs in history were checked: clean. `tools/privacy-check.sh` now
    also reads `.gz` files (it saw them only as binary), tested on a scratch
    repository.
  - Open: whether to rerun `running` outcomes serially (protocol 1.6 says every
    timeout is rerun); decision pending.
- 2026-11-17T16:43:32Z: **protocol 1.10 approved and committed** (d5b1e45;
  approval in chat: "Yes, do it"). Every container now gets `--dns 192.0.2.1
  --dns-search .`. Testing the flag showed a second host value Docker copies in:
  the DNS **search domain** (a private network name). It was in nothing
  committed, in no commit in history, and not in the T7 archive; it was added
  to the private pattern list (outside the repo). T7 `running` outcomes are
  logged, not rerun (PROTOCOL section 9, with the evidence). The rerun rule was
  written after seeing T7's records; applied to them it selects one image.
- 16:43:37Z to 16:51:42Z: **T7 serial rerun** of that image, `arm32v6/docker`
  (clean control), run `2026-11-17-sweep-2`, protocol 1.10, 1 worker, nothing
  else running.
  | Platform | Outcomes | Wall times (s) |
  |---|---|---|
  | P1 | 3 error, 2 running | 60.2, 35.7, 23.1, 53.3, 60.1 |
  | P2 | 4 error, 1 running | 58.1, 41.6, 51.0, 60.2, 38.3 |
  Alone it behaves as it did under load: the Docker daemon inside fails to set up
  `iptables` after a variable time, sometimes after the limit, on both CPUs
  alike. No SIGILL. The difference between P1 and P2 in T7 was timing, not the
  CPU; the image stays a clean negative control.
- **To the board validation set (D2)**, from T7: `bonukai/mediatracker:0.2.5` and
  `nriver/trilium-cn:0.63.7` (segfault on P2 only), and
  `lpsm-dev/docker-crypto-miner` (exits 1 on P2 only).
- **Audit and report preparation** (while waiting for the Zero W).
  - Every run folder (18) is in this notebook and committed; every run records the
    protocol version in force, except the two workstation benchmarks (noted
    above). Notebook fixes committed (6baad96): the incomplete "two mistakes"
    note, the missing 1.8 and 1.9 proposal entries, T10 preparation, hardware
    status.
  - `docs/report-plan.md` (ba22d8b; a working file, left out of the release): report outline mapped
    to evidence, open items, and a publishing checklist. It found that the scan
    results (`results/`) and raw API responses (`data/raw/`) are not in git; they
    go to Zenodo after a privacy review.
  - [proposals/validation-1.11.md](proposals/validation-1.11.md) (7cf40d6):
    proposed, not approved.
  - [P4-DAY.md](P4-DAY.md) (338632c): Zero W runbook, collecting every P4
    prediction with where it was committed.
- 16:57:54Z: **T8 collector committed** (32b9043) after a 3-repository tooling
  check into a scratch folder (not a result). The check showed that GHCR images
  without a source label get only I1, as the protocol specifies; reported as a
  limit. Collection started right after, into `lab/intent/`, with no T7 outcome
  in its output.
- **Tier 1 analysis script** ([analysis/analyze.py](../analysis/analyze.py),
  a50180f), implementing analysis plan sections 1 to 4 and 6. Two bugs of mine
  found in the first output and fixed before commit: the join between scan
  results and the sample used `name:tag` where results use `name:tag@digest`
  (so "GitHub-sourced" read 0), and Docker Official Images were found by a name
  heuristic instead of the sample's `official` source. Statically broken (either
  level): 541 of 1,685 tags, 32.1% (95% CI 29.9 to 34.4). This is the static
  count before the validated correction (plan section 5); `system` files, which
  include runtime-dispatch libraries, are the largest origin (352 tags).
- 2026-11-17T17:03:39Z: **protocol 1.11 approved** (bae33df; approval in chat:
  "Approve 1.11").
- **T11 validation list drawn** with [`lab/harness/validation.py`](harness/validation.py)
  (seed 20261118): [lab/validation/t11-list.json](validation/t11-list.json), 66
  images, 3,406 MiB compressed, 26 with a T2 command; 1 image over 300 MiB
  skipped and replaced. Committed before any P4 run.
  - Correction made on inspecting the first draw, before committing it: the same
    arm/v6 image appeared under several names (NetAlertX three times, go2rtc
    twice), which would count one test several times. The script now takes each
    arm/v6 manifest digest once (alphabetically first name), and the list was
    redrawn with the same seed. In T7, the 137 G1 tags are 116 distinct images.
  - G1 strata (distinct images in T7, drawn): system 43, 9; other 25, 6;
    python-wheel 20, 6; local 18, 5; mixed origins 10, 4. Seven of the nine
    system picks are HashiCorp images, as in the population.
- 17:05:36Z to 17:05:57Z: **T11 tooling check** on P2, first 2 images of the list
  (not a result): both `crash-sigill` 5 of 5 in T1 and T2, as listed. Kept in
  `lab/runs/tooling/2026-11-17-t11-P2-tooling-check/`. My first attempt to move it
  there used `git mv -k`, which skips untracked folders without an error, so the
  full run started at 17:06:08Z took the next number: **`2026-11-17-t11-P2-2`**
  is the real P2 run of T11 (serial, one container at a time).
- **AI use, recorded at my request** ([docs/ai-use.md](../docs/ai-use.md)). This
  study is carried out with Claude (Anthropic), model Claude Opus 5.5, effort
  setting "medium", through Claude Code in the Claude desktop app on the
  workstation, and followed from a phone through the app's remote connection.
  Disclosure rules read on their own pages first: COPE's position (methods
  section; AI cannot be an author), ACM's policy updated 2026-05-14 (AI used in
  the research itself described in detail in the methods), IEEE's guidelines
  (acknowledgments). COPE's and ACM's pages refuse scripted requests, so they
  were read in the app's browser.
- **Reporting guides** ([docs/reporting-guides.md](../docs/reporting-guides.md)):
  ACM SIGSOFT Empirical Standards (General, Repository Mining, Benchmarking; read
  at commit 9da190db), and three peer-reviewed container image studies as
  structural models. Writing that file, the assistant first gave a wrong title
  for Zhao et al. from memory; corrected to the verified one in related work
  before commit.
- **T8 collector stopped at record 91** (about 17:07Z, from its log): GitHub's
  issue search refused one query with HTTP 422, because the image's source label
  names a repository that has since been renamed; the repository and contents
  endpoints follow renames, search does not. The 91 records written are
  complete. Fix (e51d0d3, 17:09:36Z): API calls use the canonical name the
  repository endpoint returns, and a refused search is recorded instead of
  stopping the run. Resumed right after; it skips the 91 done. My background
  command reported exit 0 because the last command in it was `tail`, so the stop
  was found by reading the log, not from the exit status; the resumed run logs
  the collector's own exit status.
- **T11 on P2, run `2026-11-17-t11-P2-2`**, 17:06:08Z to 17:22:39Z: images 1 to 17
  of 66 done, then **stopped by the ready-state rule** before image 18: the
  workstation's 1-minute load stayed at or above 2 for 600 s (2.03 to 2.80). The
  rule worked as intended. All 17 images done gave the same T1 outcome set as in T7 (all G1,
  `crash-sigill`), and all 10 with a T2 command gave `crash-sigill` in T2.
  `t11.py` gained `--start N` so the rest of the list continues as a new run
  from image 18, instead of repeating 1 to 17.
- `batch.check_ready` (used by `batch.py` and `t11.py`): on the workstation, a
  load or memory shortfall now pauses a run until the ready state is met, instead
  of stopping it after 10 minutes. Boards keep the stop. Nothing runs before the
  ready state holds, so results are unaffected. Tested with simulated readings.
  Applies to runs started after this commit; the T11 run started at about 17:31Z
  (`2026-11-17-t11-P2-1`) still has the old behavior. That run continues the list from image 18 (its `config.json` has `start_image: 18`). It took number 1, not 3, because moving the tooling check out had freed that name; so `t11-P2-2` holds images 1 to 17 and `t11-P2-1` images 18 to 66.
- **libwebp, fixed yet?** (read-only checks from protocol 1.9 section 6, done
  early on request; T10 is unaffected): [lab/webp/upstream-status.md](webp/upstream-status.md).
  Trixie still has 1.5.0-0.1. Probable cause: Debian's libwebp packaging moved
  from autotools to CMake (Debian #1040972), and upstream's CMake build never
  sets `WEBP_HAVE_NEON_RTCD`, which only autotools sets; still so in v1.6.0 and
  on `main`. No report found in Debian's or Raspbian's trackers or on the web.
  - Then, after approval in chat ("Yes check it please"): Raspbian's
    `libwebp7_1.6.0-0.1_armhf.deb` (271,976 bytes) downloaded and read the same
    way as in T9. **Same always-yes NEON check** (`return feature == 6`, no
    `/proc/cpuinfo`). The newest packaged libwebp is affected too, by static
    reading.
- 2026-11-17T16:57:54Z to 17:56:11Z: **T8 collection** (protocol 1.7), 561 of 561
  repositories, collector exit 0, no failed issue searches; committed before the
  join (b8a84a7, 17:56:28Z). Then joined to T7 and analyzed with
  [`lab/tools/intent-analyze.py`](tools/intent-analyze.py)
  ([result](intent/t8-analysis.md)).
  - By the pre-registered rule, of 117 crashing repositories: 73 intended
    (62.4%, 95% CI 53.4 to 70.6), 0 incidental, 44 unclear.
  - **A flaw in my rule, found in the result:** it counts any arm/v7 build as
    intent, but the commonly shared platform lists all include arm/v7, so a copied
    list makes a repository "intended" and "incidental" cannot occur for it; 55 of
    the 73 qualify only that way. The rule's result stays the primary one, as
    registered. An exploratory table, marked as written after seeing the data,
    drops that criterion: 18 of 117 crashing repositories name ARMv6 hardware or
    arm/v6 in their documentation; 99 do not.
  - Issue reports: "illegal instruction" appears in issues of 17 of 73 crashing
    repositories with a source, against 16 of 187 flagged non-crashing and 2 of 39
    clean ones.
  - Most shared list: `linux/amd64,linux/arm/v6,linux/arm/v7,linux/arm64`, in
    build files of 37 different GitHub owners.
- **T11 on P2, run `2026-11-17-t11-P2-1`** (images 18 onward), 17:31:18Z to
  18:23:45Z: images 18 to 52 done, then **stopped by my own stop rule, wrongly**.
  `t11.py` counted "3 infra outcomes in a row" per run, so one image whose real
  outcome is `infra` (image 52, `brimstone/blinktd`: no default command, as in T7)
  stopped the run by itself. The protocol's rule is about tooling failures. Fixed:
  the rule now counts images, not runs, and ignores images whose `infra` matches
  T7 or is "exec format error". Images 1 to 52 so far: every T1 outcome set equals
  T7's (30 G1, 10 G2, 12 G3). T2: all 23 G1 commands `crash-sigill`; of the 2 G2
  commands, one `crash-sigill` and one `exit-0`.
- **T11 on P2, run `2026-11-17-t11-P2-3`** (images 53 to 66), 18:24:24Z to
  18:47:29Z, with the fixed stop rule; no stop. **T11 on P2 is complete**: 66 of 66
  images over runs `t11-P2-2` (1 to 17), `t11-P2-1` (18 to 52), and `t11-P2-3`
  (53 to 66), 460 runs, serial, protocol 1.10 settings.
  - **Serial P2 reproduces T7's parallel P2 exactly:** for all 63 images outside
    G5, the T1 outcome set equals T7's (G1 30, G2 10, G3 20, G4 3).
  - G5 (mislabeled), as expected not testable by emulation here: 2 `infra`, 1
    `exit-0` (x86-64 programs run natively on the workstation).
  - **T2, loading the flagged file directly:** all 23 G1 commands `crash-sigill`.
    G2 (flagged, no crash at startup): `p3terx/aria2-pro`'s `aria2c --version`
    `crash-sigill`, and `avpnusr/sabnzbd-dev`'s `import sabctools.sabctools`
    `exit-0`. G4: `lpsm-dev/docker-crypto-miner`'s `xmrig --version`
    `crash-sigill` (its T1 exits 1 before reaching xmrig). So "broken on use" is
    real for at least two images that start fine.
  - Ready for the P4 half of T11 on the Zero W.
- **Claim level, first look (exploratory, before any protocol):** the 117 crashing
  repositories split by the strongest claim T8's term matching found in their
  docs: 1 names ARMv6 hardware, 17 name the arm/v6 platform only, 4 name
  Raspberry Pi generally, 82 say nothing, 13 have no docs found. Seen before
  writing [proposals/claims-1.12.md](proposals/claims-1.12.md) (proposed, not
  approved), which measures the same question with a fixed rubric, blinded
  coding, and two coders.
- 2026-11-17T19:00:19Z: **protocol 1.12 approved** (a2690f8; approval in chat:
  "Yeah this is good").
- **T12 preparation**, before any coding: prep tool committed (be15759), run
  until 19:11:11Z. 345 repositories (117 crashing, 117 of 332 flagged with no
  crash, 111 clean), seed 20261119; sheet without groups, coder B's 40 drawn,
  source texts fetched (244 Docker Hub descriptions, 34 empty; 178 READMEs, each
  with its commit). The key (id to group) is kept outside the repository; its
  SHA-256 `26c57376...07aafa` is in `lab/claims/config.json` (fd7778a).
- Coder B's sheet (`lab/claims/coder-b-sheet/`) published as a private page that
  saves each entry to its own storage, which I read back afterward. Its README
  links are pinned to the fetched commits. One fix before publishing: where the
  Docker Hub description was empty, the sheet first still linked the page, while
  coder A gets no text for it; the link was removed so both coders see the same
  sources (b79a523). Storage read back empty after publishing.
- 2026-11-17T19:41:49Z (from `/var/log/dpkg.log`, local time converted): a system
  update on the workstation upgraded `docker-compose-plugin` from 5.7.1 to 5.8.0,
  which the workstation baseline lists. No test uses Compose (every harness calls
  `docker run`). The held packages are unchanged: `docker-ce` 29.10.0,
  `containerd.io` 2.4.2, `qemu-user-static` 8.2.2, `binfmt-support` 2.2.2;
  kernel unchanged (7.0.0-43). The other upgrades in that update were graphics
  and sound packages, which no test uses.
- **Amendment 1.12.1** (f6089b5, 19:29:37Z, before any coding; asked for in
  chat): `lab/tools/claims-sources.py`, finished 19:44:11Z.
  - Prompted by a question about `storjlabs/linksharing`, whose Docker Hub tag
    page shows only amd64: its `latest` is unchanged since the freeze (digest
    `70baec73...`) and lists amd64, arm/v6, and arm64; the repository has 4,636
    tags, mostly per-commit amd64-only builds, and Docker Hub lists newest first,
    so `latest` is buried. Both coders' instructions now say only the Docker Hub
    Overview counts, not the Tags tab.
  - Sources: 16 GHCR repositories without a source label got their GitHub source
    from GitHub's own package-to-repository link; every GHCR repository now has
    one. 25 repositories (Docker Hub, empty description, no label) still have no
    readable source.
  - Links: all 438 Docker Hub and pinned README links answered 200.
  - Drift (context only): of 395 sampled tags, 381 still point to the frozen
    image; 14 changed, and all 14 still list linux/arm/v6.
  - Coder B's sheet republished with the completed links (now 2 of 40 with no
    source, was 7). Still no coding by either coder.
- T12: an exploratory follow-up was added to the proposal before any result (a
  manual source search for repositories coded "unreadable", after both coders
  finish), prompted by coder B finding, outside the coding sources, where one
  sheet repository's code lives. That repository stays coded from the fixed
  sources only.
- T12 wording, at coder B's correction: a missing source means **the image links
  none** (no source label, empty Docker Hub description), not that none exists;
  one sheet repository's GitHub repository exists but is not linked from its
  image. The sheet now says "No GitHub source linked from the image" and names
  the flag "No linked source"; `CODING.md` defines `unreadable` the same way. The
  report uses "no linked source" for these 25, never "no documentation". The
  rubric and the codes' meaning are unchanged.
- **Zero W SD card**: Silicon Power 32 GB microSDHC, UHS-I, U1, labeled "3D NAND",
  no A1 mark (label read 2026-11-17). Written with Raspberry Pi Imager 2.0.12,
  Raspberry Pi OS Lite (32-bit) Trixie 2026-10-06, through the SanDisk SDDR-409
  USB-C reader. Two writes completed but Imager's verify failed both times
  ("Error reading from storage"): the kernel log shows a read stalling for 30 s,
  then a USB reset, early in the read-back each time (about 22:03:45Z and
  22:10:00Z, from `dmesg -T`, which can drift slightly), at different sectors.
  Then, with nothing written first, a direct read of 1,000 MiB from the card ran
  at 99.5 MB/s with no stall, so the card reads normally at rest; the stalls
  follow a large write to this slow (U1) card.
  - **Write checked independently:** the root partition on the card (2,239,758,336
    bytes from offset 545,259,520) is byte-identical to the verified image from T9,
    compared with `cmp` after `blockdev --flushbufs` so every byte came from the
    card, not the cache. The boot partition holds Imager's settings, so it is
    checked on the board with `dpkg --verify` after first boot.
  - The same kernel log shows identical 30 s read stalls at about 2026-11-17T00:13Z,
    during zero2w's first flash. The note above blamed that failure on Imager
    1.8.5's settings format ("not confirmed"); the reader stalling is another
    possible cause. Neither is confirmed.
- **Power change, 2026-11-17.** zero2w shut down cleanly (`sudo poweroff`, idle
  beforehand: no containers, load 0.14, 0x0) and moved from the workstation's USB
  3 port to the Nekmit FY-0503000 wall charger (dual USB-A, 5 V, 3.1 A shared
  between the ports). After the move: system `running`, `get_throttled` 0x0, core
  1.2563 V, 33.8 °C (about 3 minutes after boot). The Zero W is on the other port
  of the same charger, through a micro-USB cable with an inline power switch.
  zero2w's package state is unchanged, so its baseline stays valid.
- **Zero W does not boot from its Silicon Power card; the board itself works.**
  With the card in, powered through PWR IN (charger, then a workstation USB 3
  port, with two cables), the activity LED never lit and the board never joined
  the network. With no card, it did not appear as a USB boot device either
  (inconclusive: the cable's data wires were not proven). The decisive test: with
  zero2w shut down cleanly, its SanDisk card went into the Zero W, which lit up at
  once; it was unplugged within seconds and the card went back to zero2w.
  - **zero2w checked afterward against its baseline** (read-only, fresh
    inventory): package list identical (667 of 667, same versions); differences
    only in live state and in the three test images loaded during this morning's
    runs. Files changed in the last hour are `/etc/hosts`, `/etc/resolv.conf`, and
    two netplan profiles, all written by zero2w's own boot (cloud-init's network
    stage, 18 to 19 s after start, same second as the `/etc/hosts` time). Its
    journal is kept in memory only, so the brief Zero W power-up cannot be seen
    there; nothing on disk points to it. zero2w's baseline stays valid.
- **Zero W card, final** (2026-11-17, evening): a SanDisk Extreme 32 GB microSDHC
  (A1, U3, V30), the second card of the 2-pack whose first card is zero2w's,
  replaces the Silicon Power card.
  - **Cause of every failed flash: the card reader, not the cards.** Imager's
    verify failed on the SanDisk too (at 56%), with the same kernel signature as
    on the Silicon Power card: a read stalls for 30 s, then a USB reset of the
    SanDisk SDDR-409 reader. On a failed verify, Imager deliberately wipes the
    card's first 1 MiB (partition table) so it cannot boot, which is why the
    Silicon Power card had a zeroed first MiB and an otherwise exact image, and
    why the Zero W stayed dark.
  - **Written without Imager:** `dd` of the T9-verified image
    (`2026-10-06-raspios-trixie-armhf-lite.img`) to the card, 35.5 s at 78.5
    MB/s; then, after a pause, the **whole card compared with the image, byte
    for byte, read from the card** (`blockdev --flushbufs`, `cmp`): identical.
  - **First-boot settings copied from zero2w** so both boards are configured the
    same way: zero2w's `user-data`, `network-config`, and `meta-data` from its
    boot partition, with exactly two changes: hostname `zerow`, and a new
    first-boot instance id (also added to `cmdline.txt` with the Wi-Fi country,
    as Imager does). The files hold the Wi-Fi password and login hash; they are
    kept outside the repository and never printed. On the card, 444 boot files:
    the four settings files differ from the image, the other 440 are identical.
  - The desktop automounted the root partition read-write for a few seconds
    before it was unmounted; that changes only its mount count and time.
- 2026-11-17T23:05:07Z: **Zero W first boot, read-only check** (HARDWARE-SETUP
  step 2): hostname `zerow`, `uname -m` **`armv6l`**, Raspberry Pi Zero W Rev 1.1,
  Raspbian GNU/Linux 13 (trixie), 426 MiB memory, root file system expanded to
  29 GB (2.1 GB used), `get_throttled` 0x0 on the shared Nekmit charger, 43.3 °C
  (bare board), up 7 minutes. SSH answered about 100 s after first being tried,
  after first boot's own reboot. The board's address is reserved on the router
  and kept only in the private boards file.
- **Zero W setup completed** (HARDWARE-SETUP steps 3 to 5). Logs, with the board
  address and user name redacted: [update](zerow/2026-11-17-update.log) (`apt-get
  update && full-upgrade`: 45 upgraded, 11 new, then reboot) and
  [Docker install](zerow/2026-11-17-install-docker.log) (`docker.io`, 19 new
  packages; user added to the `docker` group).
  - Docker 26.1.5 (`linux/arm`) runs without `sudo`; kernel `6.18.60+rpt-rpi-v6`;
    system `running`, 0x0, 43.3 °C.
  - **Baseline** [zerow/2026-11-17-baseline.txt](zerow/2026-11-17-baseline.txt):
    669 packages. Against zero2w's 667: every package the tests use is the same
    version (libwebp7 1.5.0-0.1, libssl3t64 3.5.9, libnss3, libgcrypt20,
    docker.io, containerd, runc, python3.13, raspi-firmware, libc6). The
    differences: camera libraries released after zero2w's update (libcamera,
    rpicam), `rpi-eeprom` (Pi 4 and 5 only), and arm64 kernel packages neither
    board boots.
  - **Hashes:** `libcrypto.so.3` is `9d61984c...` on both boards; `libwebp.so.7.1.10`
    is `daeb8528...` on both boards and in the T9 Trixie image.
  - **`dpkg --verify`:** the same 12 changed files on both boards (Raspberry Pi
    OS's own edits under `/etc`, and `/usr/lib/modprobe.d/g_ether.conf`), plus 2
    files a normal user cannot read; every other packaged file, the kernel and
    firmware on the boot partition included, matches.
  - From here on, zerow is frozen like zero2w: no package changes until testing
    is finished, unless recorded here with a new baseline.

## 2026-11-18 (UTC)

### 2026-11-17T23:42 to 01:34: first batch on the Zero W (P4)

`batch.py P4:controls P4:decode P4:probes P4:webp P3:webp P4:bench`, protocol
1.10, log `logs/batch-P4.log` (exit 0). Every step started from the ready state;
`get_throttled` 0x0 throughout, 37.9 to 47.1 °C before runs. No stop rule was
hit. Every SSH session logged in (the `sshd-session` and `libcrypto` prediction
held). Run records below, as written by `notebook-entry.py`:

- **`2026-11-17-P4-1`**, platform P4, protocol 1.10, 23:42:15 to 00:04:32 UTC, 55 runs.
  - Matching kernel log lines: 0.

  | Test | Outcomes | Wall time, median (min to max) |
  |---|---|---|
  | C1 T1 | 5 stopped-at-limit | 30.02 s (30.01 to 30.03) |
  | C1 T2 _speedups.cpython-314-arm-linux-musleabihf.so | 5 signal-11 | 9.35 s (9.21 to 9.82) |
  | C2 T1 | 5 stopped-at-limit | 30.03 s (30.02 to 30.03) |
  | C2 T2 markupsafe (unflagged counterpart of C1) | 5 exit-0 | 9.60 s (9.40 to 10.15) |
  | C3 T1 | 5 signal-11 | 23.77 s (22.82 to 24.71) |
  | C3 T2 uv | 5 signal-11 | 6.07 s (5.95 to 6.63) |
  | C3 T2 uvx | 5 signal-11 | 6.29 s (5.96 to 6.78) |
  | C3 T2 cd.cpython-314-arm-linux-musleabihf.so | 5 signal-11 | 8.57 s (8.09 to 9.06) |
  | C3 T2 md.cpython-314-arm-linux-musleabihf.so | 5 signal-11 | 8.19 s (8.16 to 8.57) |
  | C4 T1 | 5 stopped-at-limit | 30.03 s (30.00 to 30.03) |
  | C5 T1 | 5 exit-0 | 5.51 s (5.45 to 6.28) |

- **`2026-11-18-decode-P4-1`**, platform P4, protocol 1.10, 00:09:58 to 00:24:30 UTC, 60 runs.
  - Before each run: 42.2 to 46.0 °C; get_throttled throttled=0x0.
  - Matching kernel log lines: 0.

  | Test | Outcomes | Wall time, median (min to max) |
  |---|---|---|
  | T3 clip-a auto | 5 ok | 9.57 s (9.51 to 10.38) |
  | T3 clip-a c-only | 5 ok | 9.52 s (9.36 to 9.63) |
  | T3 clip-b auto | 5 ok | 9.73 s (9.72 to 10.53) |
  | T3 clip-b c-only | 5 ok | 10.12 s (9.77 to 12.21) |
  | T3 clip-c auto | 5 ok | 9.76 s (9.55 to 10.18) |
  | T3 clip-c c-only | 5 ok | 9.97 s (9.85 to 10.41) |
  | T3 clip-d auto | 5 ok | 10.26 s (10.19 to 10.92) |
  | T3 clip-d c-only | 5 ok | 10.67 s (10.40 to 11.42) |
  | T3 clip-e auto | 5 ok | 12.06 s (11.59 to 12.40) |
  | T3 clip-e c-only | 5 ok | 12.01 s (11.71 to 12.34) |
  | T3 clip-f auto | 5 ok | 10.12 s (9.95 to 10.29) |
  | T3 clip-f c-only | 5 ok | 10.28 s (9.95 to 10.70) |

- **`2026-11-18-probes-P4-1`**, platform P4, protocol 1.10, 00:26:59 to 00:38:28 UTC, 90 runs.
  - Matching kernel log lines: 0.

  | Test | Outcomes | Wall time, median (min to max) |
  |---|---|---|
  | T5 ctl-nop | 5 ok | 5.81 s (5.47 to 6.17) |
  | T5 ctl-thumb1 | 5 ok | 5.62 s (5.51 to 7.57) |
  | T5 ctl-v6-ldrex | 5 ok | 5.74 s (5.63 to 5.89) |
  | T5 ctl-v6-rev | 5 ok | 5.48 s (5.44 to 6.11) |
  | T5 ctl-v6k-clrex | 5 ok | 5.97 s (5.68 to 6.32) |
  | T5 ctl-vfpv2-add | 5 ok | 5.73 s (5.49 to 5.85) |
  | T5 dep-swp | 5 ok | 5.90 s (5.61 to 6.30) |
  | T5 neon-vadd | 5 crash-sigill | 5.84 s (5.60 to 5.93) |
  | T5 thumb2-addw | 5 ok | 5.62 s (5.54 to 6.03) |
  | T5 v6t2-movt | 5 crash-sigill | 5.79 s (5.54 to 6.65) |
  | T5 v6t2-movw | 5 crash-sigill | 5.73 s (5.57 to 6.21) |
  | T5 v6t2-rbit | 5 crash-sigill | 5.74 s (5.38 to 6.14) |
  | T5 v6t2-ubfx | 5 crash-sigill | 5.80 s (5.60 to 6.38) |
  | T5 v7-dmb | 5 crash-sigill | 5.92 s (5.48 to 8.29) |
  | T5 v7-isb | 5 crash-sigill | 5.72 s (5.54 to 6.25) |
  | T5 v7ve-sdiv | 5 crash-sigill | 5.74 s (5.57 to 5.92) |
  | T5 vfpd32-d16 | 5 crash-sigill | 5.65 s (5.39 to 6.24) |
  | T5 vfpv3-vmovimm | 5 crash-sigill | 5.69 s (5.50 to 5.96) |

- **`2026-11-18-webp-P4-1`**, platform P4, protocol 1.10, 00:43:51 to 00:44:14 UTC, 10 runs.

  | Test | Outcomes | Wall time, median (min to max) |
  |---|---|---|
  | T10 P4-native P4 w1-lossy.webp | 5 crash-sigill | 1.82 s (1.79 to 2.19) |
  | T10 P4-native P4 w2-lossless.webp | 5 crash-sigill | 1.80 s (1.79 to 1.90) |

- **`2026-11-18-webp-P3-1`**, platform P3, protocol 1.10, 00:44:19 to 00:44:33 UTC, 10 runs.

  | Test | Outcomes | Wall time, median (min to max) |
  |---|---|---|
  | T10 P3-native P3 w1-lossy.webp | 5 ok | 0.80 s (0.75 to 1.09) |
  | T10 P3-native P3 w2-lossless.webp | 5 ok | 0.88 s (0.74 to 1.31) |

- **`2026-11-18-bench-P4-1`**, platform P4, protocol 1.10, 00:50:37 to 01:33:56 UTC, 70 runs.
  - Before each run: 40.1 to 47.1 °C; get_throttled throttled=0x0.

  | Benchmark | Median | Min | Max | CV | Runs |
  |---|---|---|---|---|---|
  | cpu-1 | 11.61 events/s | 11.17 | 11.65 | 1.2% | 10 exit-0 |
  | cpu-all | 11.61 events/s | 11.15 | 11.67 | 1.3% | 10 exit-0 |
  | memory | 407.31 MiB/s | 396.13 | 409.62 | 0.9% | 10 exit-0 |
  | seq-write | 16.71 MiB/s | 16.59 | 16.80 | 0.4% | 10 exit-0 |
  | seq-read | 21.24 MiB/s | 21.19 | 21.26 | 0.1% | 10 exit-0 |
  | rand-read | 930.25 IOPS | 909.04 | 939.94 | 0.9% | 10 exit-0 |
  | rand-write | 276.73 IOPS | 275.58 | 277.21 | 0.2% | 10 exit-0 |

**Against the predictions in [P4-DAY.md](P4-DAY.md)** (all written before this batch):

- **T10 libwebp, the main result: confirmed on real hardware.** Debian's own
  `libwebp7` 1.5.0-0.1, on its own Raspberry Pi OS Trixie, on a Raspberry Pi
  Zero W, is killed by SIGILL (exit 132) decoding both a lossy and a lossless
  WebP, 5 of 5 each. The same files decode on zero2w (P3), 5 of 5 each.
- **T3 decode:** as predicted, all 60 `ok` (MD5 equal to the reference).
- **T5 probes:** 17 of 18 as predicted. **Miss: `thumb2-addw` exits 0 on P4**
  (predicted SIGILL; P2 gave SIGILL). The probe is `f100 0001` (`add.w r0, r0,
  #1`). My explanation, not yet checked against the architecture manual: on a
  CPU without Thumb-2, Thumb `BL` is two separate 16-bit instructions, so
  `f100` runs as a BL prefix (sets LR only) and `0001` as `movs r1, r0`; the
  probe then exits 0. If that holds, the instruction did not trap: it ran as
  something else. The probe only checks that it was not killed, so "ok" here
  does not mean the instruction worked. QEMU's arm1176 model traps it instead.
- **Controls:** C2, C4, C5 as predicted. **Miss: C1 T2 and all of C3 (T1 and
  the four T2 files) are killed by SIGSEGV (signal 11), not SIGILL**, 5 of 5
  each, on P4; P2 gave SIGILL for all of them. These files hold Thumb-2 code
  (T4 on P2). Same explanation as `thumb2-addw`: on the real CPU much Thumb-2
  code runs as unrelated 16-bit instructions until it touches a bad address,
  rather than trapping at once. Kernel log: 0 matching lines (the kernel
  printed nothing about these faults), so the faulting address and
  instruction are not in the records.
- **Consequence for T11 (not yet run on P4):** its pre-registered 2x2 is P2
  SIGILL against P4 SIGILL. On the real CPU, ARMv7 code can end in SIGSEGV
  (or, as `thumb2-addw` shows, not at all), so an exact-signal comparison
  would count these as disagreements about the CPU. T11 on P4 waits for a
  protocol amendment (to be proposed, needs approval) that fixes how crash
  signals are compared, written before any T11 run on P4. The predictions
  above stay as they were; the misses stand as misses.

### Protocol 1.13 approved

- **Protocol 1.13 approved** ("Approve 1.13"), from
  [proposals/signals-1.13.md](proposals/signals-1.13.md) (draft 7cdb7f9), after
  the first P4 batch and before any T11 run on P4. Harness version strings are
  now 1.13 (`run.py`, `probes.py`, `decode.py`, `webp.py`, `sweep.py`,
  `bench.py`); nothing else in those tests changed.
- **Section 2's source, checked:** ARM DDI 0100I, A7.1.17 "BL, BLX (1)": before
  Thumb-2, BL and BLX are two 16-bit instructions (H == 10 sets LR; H == 11 or
  01 branches), and an unpaired half is UNPREDICTABLE. Read from a copy whose
  SHA-256 is `c441eb7f981f3beb5ad901716808cd54d86e9b41aa68b42a2ce9701831b0b7ea`.
- **zerow, read-only:** `kernel.print-fatal-signals` is 0; `dmesg` readable.
- **Section 4a probes built:** `lab/probes-1.13/make-probes.py` (same pinned
  assembler, linker, and flags as `lab/probes/`), two Thumb probes that exit
  with r0. Disassembly: `thumb2-addw-r0` holds `f100 0001` like `thumb2-addw`.
  Image `armv6study-probe:1.13` (`FROM scratch`, same Dockerfile as 1.5),
  index `sha256:416c6253...`, saved as `lab/tools/images/armv6study-probe-1.13.tar.gz`
  (SHA-256 `da26bc9c62c15b53cf7a5875484c40eddce254dc98547d3b198ed300d5b89811`).
  The 1.5 probes and image are unchanged (`sha256sum -c` passes).
  `probes.py --set 1.13` runs them (outcome `exit-<n>`); batch step
  `probes113`. Expected outcomes: [probes-1.13/EXPECTED.md](probes-1.13/EXPECTED.md),
  committed before any run.

### 02:12 to 02:15: protocol 1.13 probes on the boards (section 4a)

`batch.py P4:probes113 P3:probes113` (log `logs/batch-probes113-boards.log`, exit 0). A first batch with P1 first was stopped by me before any run, because the workstation was not idle and the boards would have waited behind it (no run folder was made). P1 and P2 run later, when the workstation is idle.

- **`2026-11-18-probes113-P4-1`**, platform P4, protocol 1.13, 02:12:07 to 02:14:09 UTC, 10 runs.
  - Matching kernel log lines: 0.

  | Test | Outcomes | Wall time, median (min to max) |
  |---|---|---|
  | T5 ctl-thumb1-r0 | 5 exit-1 | 5.67 s (5.49 to 6.13) |
  | T5 thumb2-addw-r0 | 5 exit-0 | 5.72 s (5.47 to 6.01) |

- **`2026-11-18-probes113-P3-1`**, platform P3, protocol 1.13, 02:14:11 to 02:15:18 UTC, 10 runs.
  - Matching kernel log lines: 0.

  | Test | Outcomes | Wall time, median (min to max) |
  |---|---|---|
  | T5 ctl-thumb1-r0 | 5 exit-1 | 2.36 s (2.00 to 6.96) |
  | T5 thumb2-addw-r0 | 5 exit-1 | 2.48 s (2.22 to 3.28) |

- **As predicted ([probes-1.13/EXPECTED.md](probes-1.13/EXPECTED.md)):** on the Zero W, `thumb2-addw-r0` exits 0 in 5 of 5 runs while the control `ctl-thumb1-r0` exits 1; on the Zero 2 W both exit 1. The ARM1176 ran `add.w r0, r0, #1` without trapping and without adding: it executed something else. This fits the reading of ARM DDI 0100I A7.1.17 in the proposal (an unpaired BL first half, then `movs r1, r0`), and rules out "the add happened".
- `lab/harness/faultdiag.py` (section 4b) written; it checked `kernel.print-fatal-signals` on zerow (0) and refused to run, as designed. Nothing on the board was changed.

### 02:15 to 02:19: protocol 1.13 probes on the workstation (P1, P2)

`batch.py P1:probes113 P2:probes113` (log `logs/batch-probes113-ws.log`, exit 0).

- **`2026-11-18-probes113-P1-1`**, platform P1, protocol 1.13, 02:15:24 to 02:15:28 UTC, 10 runs.
  - Matching kernel log lines: 0.

  | Test | Outcomes | Wall time, median (min to max) |
  |---|---|---|
  | T5 ctl-thumb1-r0 | 5 exit-1 | 0.28 s (0.28 to 0.36) |
  | T5 thumb2-addw-r0 | 5 exit-1 | 0.29 s (0.29 to 0.33) |

- **`2026-11-18-probes113-P2-1`**, platform P2, protocol 1.13, 02:18:58 to 02:19:03 UTC, 10 runs.
  - Matching kernel log lines: 0.

  | Test | Outcomes | Wall time, median (min to max) |
  |---|---|---|
  | T5 ctl-thumb1-r0 | 5 exit-1 | 0.32 s (0.31 to 0.34) |
  | T5 thumb2-addw-r0 | 5 crash-sigill | 0.68 s (0.67 to 0.70) |

- **All 8 cells of [probes-1.13/EXPECTED.md](probes-1.13/EXPECTED.md) as predicted:** the control exits 1 everywhere; `thumb2-addw-r0` exits 1 on P1 and P3, SIGILL on P2, and 0 on P4. QEMU arm1176 traps the instruction the real ARM1176 runs as something else.

### 02:44 to 02:51: section 4b, fault addresses on the Zero W

- **Board change, with approval ("go"):** the user ran
  `sudo sysctl kernel.print-fatal-signals=1` on zerow (run time only). Then
  `faultdiag.py --ssh <zerow> C1:T2 C3:T1`, one run each, run
  `2026-11-18-faultdiag-P4-1` (not a result run): both SIGSEGV (exit 139), as in
  the batch; the kernel logged a register dump for each
  (`kernel-log-full.txt`). The user then ran `sudo sysctl
  kernel.print-fatal-signals=0`; I read it back as 0 before anything else ran.
  Both images were pulled for this and removed afterward; zerow has 0 containers.
- **Both crashes: CPU in Thumb state** (`psr 80000030`, "ISA Thumb", user mode),
  r0 = r1 = r2 = 0, r3 = PC - 1.
- **Located, offline on the workstation** (files copied out of the same image
  digests with `docker create` and `docker cp`/`export`, then removed;
  disassembly with the pinned `armv6study-disasm:1.3`):
  - **C1:** markupsafe `_speedups...so` (SHA-256
    `8c5ca5233f4f19b8e3800e2c0b279325957adc0528d729e8cc6f201310a829ac`, tags
    v7, Thumb-2, VFPv3-D16). r6 = r10 = base + 0x1eec (its `.fini_array`)
    gives base `b67ba000`, so PC = offset **0x4b6**. At 0x4b4 is `frame_dummy`,
    the library's `.init_array` entry (`0x4b5`, Thumb), whose first instruction
    is `f44f 5c80` (`mov.w ip, #4096`, compiler stack-probe code).
  - **C3:** of the 113 shared libraries in the certbot image, 4 keep a
    `frame_dummy` symbol; exactly one has `.fini_array - frame_dummy` = r6 -
    (PC - 2) = 0x1497c: charset_normalizer `cd...so` (SHA-256
    `1429568ac9a741f7bcfbbc53a3a8738c33fa78b59d1c8f25733b7074acac65f1`).
    Its `frame_dummy` is at 0x62c4 (`.init_array` = `0x62c5`), and its first
    instruction is the same `f44f 5c80`.
- **The ARMv6 reading predicts both register dumps exactly.** Read as Thumb-1
  (ARM DDI 0100I A7.1.17), `f44f` is a BL first half: LR = entry + 4 +
  (SignExtend(0x44f) << 12) = entry + 4 - 0x3b1000. For C1 that is
  `b64094b8`, for C3 `b4b762c8`: both equal to the logged LR. The next
  halfword, `5c80`, is a 16-bit `ldrb r0, [r0, r2]`, a load from address 0
  (r0 = r2 = 0), so the fault is at entry + 2: the logged PC in both cases.
- **So:** on the Zero W, these two images die in a library constructor that
  runs when Python loads the extension, before any of the package's own code,
  at the first Thumb-2 instruction, and the kernel reports SIGSEGV rather than
  SIGILL because the CPU ran that instruction as two older ones. QEMU arm1176
  reports SIGILL for the same instruction.
- Housekeeping (logs are not committed): a cleanup command meant for one
  dry-run log also deleted batch.py's own copies of the three probe batch logs
  of 02:01, 02:12, and 02:15. Their content survives line for line in the
  redirected logs the notebook cites (`logs/batch-probes113-*.log`) and in the
  per-step logs; the run records are untouched.

### T12: wider source search for the 68 repositories without a source (amendment 1.12.2, rule 5)

- Procedure written before running, in `lab/tools/claims-manual.py`: more
  candidates (unverified code-search hits in a CI, build, or README file; the
  namespace owner's repositories containing the image name; the top 5 of a
  repository search by name), each verified exactly as in revision 2. Output
  `lab/claims/manual.jsonl`. The sheet is not changed by the tool: every
  proposed source is read by hand (its evidence line) and accepted or rejected
  here, with a reason, before it reaches a coder.
- **Wider search ran** 03:16 to 03:26 UTC (`logs/t12-manual.log`, exit 0):
  68 repositories, new candidates verified as in revision 2; 17 proposals,
  51 none. **Read by hand, decisions** (`lab/claims/manual-decisions.json`):
  - **Accepted (6).** `storj/edge` for R004 `storjlabs/linksharing`, R057
    `storjlabs/authservice`, R110 `storjlabs/gateway-mt`: its Makefile line 1
    lists `gateway-mt authservice linksharing simplegateway`, and lines 204 to
    243 build and push `storjlabs/$$c` for each (the tool's evidence line, a
    `docker run` of the image in an integration test, was not itself publishing;
    the loop was found by reading the file). `storj/gateway-st` for R247
    `storjlabs/gateway` (`scripts/build-image.sh:55`, `-t storjlabs/gateway`).
    `nats-io/nats-operator` for R226 `natsio/nats-operator` (`Makefile:46`,
    `--tag natsio/nats-operator`). `drone/drone-git` for R261 `drone/git`: its
    `.drone.yml` publish step (`plugins/docker`, `repo: drone/git`); the tool
    proposed `wings-software/drone-git`, a 1-star copy, and missed the
    original because `repo:` is not in its publishing pattern.
  - **Rejected (11):** every other proposal is a project that uses the image
    (its README tells readers to run it; owner unrelated to the namespace, not
    linked from Docker Hub): R003, R026, R098, R121, R139, R141, R199, R205,
    R208, R293 ("documents" by a third party), R119 (`orgitcog/ATenBound-UI`,
    a workflow that checks out `hashicorp/boundary-enterprise` as code), and
    R240 (`seifrajhi/...`, a teaching repository holding a copy of whoami).
  - **Near miss, left without a source:** R240 `containous/whoami`. GitHub
    redirects `containous/whoami` to `traefik/whoami` (the organization was
    renamed), but no file there names `containous/whoami` and Docker Hub does
    not link it, so rule 5's back-reference is missing.
  - 62 repositories stay "no linked source".
- **Coder B:** of the 3 coded, **R004 gained a source** (`storj/edge`): it is
  recoded. R032 and R071 are unchanged. Five uncoded items also gained a
  README link since the sheet was published (R136, R198, R246, R304, R310), and
  R164's link was corrected (below). Items regenerated (protocol 1.12.2) and
  the sheet republished at the same address.
- **Link check, all sources** (`lab/tools/claims-linkcheck.py`,
  `links-1.12.2.jsonl`): 561 of 561 resolve (278 Docker Hub, 283 READMEs pinned
  to their commit). A first pass got HTTP 429 from Docker Hub for 87; the tool
  now paces and retries, and the rerun is the record. READMEs: 280 identical
  bytes; 3 identical after CRLF to LF (R106, R161, R332: the fetch tools read
  through text mode, which converts line endings; the coders see the same
  text). certbot's `README.rst` (9 items) is a symbolic link to
  `certbot/README.rst`; the stored text is the target's, and the coder link now
  points at the target path at the same commit (the old link would have shown
  GitHub's symlink page).

### 02:56 to 11:44: T11 on the Zero W (P4)

- **`2026-11-18-t11-P4-1`**, `batch.py P4:t11`, protocol 1.13 (1.11's runs
  unchanged), 02:56:37 to 11:44:29 UTC. 66 of 66 list entries handled, no stop
  rule hit, batch exit 0. 450 runs (T1 330, T2 120).

  | Test | Outcomes | Wall time, median (min to max) |
  |---|---|---|
  | T1 | 35 crash-other, 120 crash-sigill, 45 error, 30 exit-0, 20 infra, 70 running | 6.84 s (1.23 to 60.06) |
  | T2 | 35 crash-other, 85 crash-sigill, 5 error, 5 exit-0 | 6.01 s (5.40 to 19.80) |

- Board: every ready check read `throttled=0x0`; temperatures recorded at the
  checks 34.7 to 49.2 C. Between images the run waited for the ready state
  (1-minute load below 0.5) 64 times.
- Pulls (`pulls.jsonl`, 74 attempts): 8 images got `toomanyrequests` (a quota
  error) from `mirror.gcr.io` and were then pulled from Docker Hub by the same
  arm/v6 digest, as `t11.py` does. **2 entries could not be pulled at all:**
  image 52 (`brimstone/blinktd`, G3) and image 61 (`plugins/jira`, G5). For
  both, Docker on the board refused the arm/v6 manifest because the image it
  points to is `linux/amd64` ("does not match the specified platform"). On P2
  both were `infra`, as in T7. For `plugins/jira`, the prediction was "exec
  format error"; Docker refused it one step earlier, at the pull, which I score
  as a miss of the form of the prediction (the image does not run either way).
  `blinktd` is a G3 clean control that is in fact an amd64 image under an arm/v6
  label; the scanner did not class it as mislabeled. Noted for the analysis.
- Every run used the same image digests as P2 (`pulled_as` is the arm/v6
  manifest digest from the list).
- Analysis: next entry.

### T11 analysis, protocol 1.13 section 3

- Tool [`lab/tools/t11-analyze.py`](tools/t11-analyze.py), result
  [`lab/validation/t11-analysis.md`](validation/t11-analysis.md) (every image,
  every exact outcome). Rules as written in its header. One rule the protocol
  did not spell out, chosen by me and stated there: an image with `infra` on
  one side stays in the comparison if the other side has a CPU fault (so
  image 16 is counted as a disagreement, not dropped). No test of any image had
  mixed outcomes over its 5 repeats on either platform, so "all 5" and "any"
  give the same classes.
- 58 of 66 images compared. Excluded (8): G5 (61, 62, 63, not testable on P2),
  not pulled on P4 (52), `infra` on one or both sides with no fault (32, 54, 55,
  56).
- **Primary (1.13), CPU fault on P2 against CPU fault on P4:** 31 both, 1 P2
  only, 2 P4 only, 24 neither. Agreement 55/58 = 94.8% (95% Wilson 85.9 to
  98.2), Cohen's kappa 0.895.
- **As pre-registered in 1.11, SIGILL against SIGILL:** 23, 9, 2, 24. Agreement
  47/58 = 81.0% (69.1 to 89.1), kappa 0.626. The 8 extra disagreements are the
  P4 SIGSEGVs (7 G1 images, and `p3terx/aria2-pro`'s T2).
- **Predictive values:** G1, P4 CPU fault in 29 of 30 (96.7%, 83.3 to 99.4);
  by SIGILL alone, 22 of 30 (73.3%). G3, no P4 CPU fault in 16 of 16 (100%,
  80.6 to 100).
- **Predictions:** 1.11's "P4 outcome equals the P2 outcome" is not met (68 of
  90 tests equal). 1.13's "P4 CPU fault equals P2 CPU fault for every image"
  is not met (31 of 34 images with a fault on either side). 1.13's weak one,
  "P4 SIGSEGV or SIGTRAP only with a Thumb-2-marked flagged file", is met (8 of
  8; no SIGTRAP or SIGBUS occurred). G5's "exec format error": 62's stderr says
  so (tini, exit 1); 63 exited 2 (busybox `sh` read the x86 binary as a script:
  "syntax error"); 61 did not pull (Docker: the arm/v6 entry points to a
  `linux/amd64` image). The prediction's form misses for 61 and 63.
- **Exploratory (labeled as such), P4 signal among the 31 with a fault on
  both:** Thumb-2-marked flagged file: 9 SIGILL, 8 SIGSEGV; not marked: 14
  SIGILL, 0 SIGSEGV. Every P4 SIGSEGV is in a Thumb-2-marked image. A pointer
  that fits section 2 of the 1.13 proposal, not a test.

**The three disagreements, one by one:**

- **16 `ghcr.io/jokob-sk/netalertx-dev` (G1): P2 SIGILL, P4 no fault.** On P4
  the flagged code is never reached: `python3` cannot be started. T1 stderr:
  `env: can't execute 'python3': Operation not permitted`, then the image's
  startup check exits 126; T2: `exec /opt/venv/bin/python3 failed: Operation
  not permitted`. Reading the image's layers from the registry (pax headers):
  `/usr/bin/python3.14` carries `security.capability`
  `0100000200300000003000000000000000000000`, that is revision 2 with the
  effective bit, permitted CAP_NET_ADMIN and CAP_NET_RAW (`/opt/venv/bin/python3`
  is a symlink to it). Docker's default capability set has NET_RAW but not
  NET_ADMIN, and Linux refuses to exec a file with the effective bit set when not
  all of its permitted capabilities can be granted (capabilities(7),
  "capability-dumb binaries"). On P2, the workstation's `qemu-arm` binfmt entry
  has flags `POF`, without `C`, so the kernel uses the interpreter's credentials,
  never applies the file's capabilities, and python runs to the SIGILL. **An
  emulation difference that is not about the CPU.** The image is broken on the
  Zero W either way, under Docker's default settings.
- **64 `nriver/trilium-cn` and 66 `bonukai/mediatracker` (G4): P2 SIGSEGV, P4
  SIGILL.** Both crash while loading the same kind of file,
  `/app/node_modules/better-sqlite3/build/Release/better_sqlite3.node`
  (different builds, SHA-256 `c1695733...` and `ef4f0af4...`; ARMv7, Thumb-2,
  VFPv3-D16). Look on P2 (`lab/trace/t11-look/`, one run each with
  `QEMU_STRACE=1`): the SIGSEGV comes right after the loader maps the file and
  applies RELRO (`mprotect`), before any other system call, with
  `si_addr=NULL` (66) and `si_addr=0x31c` (64): while constructors run. The
  first `.init_array` entry of both files is `frame_dummy` (Thumb), whose sixth
  instruction is `cbz r3` (`b12b`), at `0xa712` (66) and `0xa6d2` (64). CBZ is
  from ARMv6T2. ARM DDI 0100I section A6.8, page A6-21, lists `1011 0001 xxxx
  xxxx` as UNDEFINED in the ARMv6 Thumb instruction set, so a SIGILL there is
  what the real ARM1176 should do, and does. **Not yet shown:** that P4's SIGILL
  is at that address (no fault registers for these runs; 1.13 section 4b covers
  P4 SIGSEGV and SIGTRAP only, and would need the `sysctl` again), and what QEMU
  does instead (no PC from QEMU's syscall trace). My reading, to test: QEMU's
  arm1176 model executes CBZ, and the fault follows from a later Thumb-2
  instruction. If so, this is the reverse of the C1 and C3 case: there QEMU
  traps and the CPU runs on; here the CPU traps and QEMU runs on.
- Under 1.11 the G4 group was "P1 and P2 differ, no SIGILL". 2 of its 3 images
  have a CPU fault on the real CPU that neither emulated CPU showed as SIGILL.

**Also seen, not counted:** 55 `dperson/transmission` (G3) was `infra` on P2
(the workstation's Docker said its manifest "does not provide the specified
platform (linux/arm/v6)", as in T7) but pulled and ran on P4 (`running`, 5/5).
52 `brimstone/blinktd` (G3) is an amd64 image under an arm/v6 entry (P4 pull
refused it), which the scanner did not class as mislabeled.

### Protocol 1.13.1 approved

- [proposals/faultdiag-1.13.1.md](proposals/faultdiag-1.13.1.md), draft 6bcc1bf,
  approved in chat ("Sounds good!"). Version strings in the harness set to
  1.13.1. Section 3a (the `sysctl` on zerow) still needs its own yes when it is
  run.

### 13:50: protocol 1.13.1 section 3b, QEMU traces on P2

- `faultdiag.py` gained T11 list cases (733f212); not used yet (that is 3a).
- `trace.py` (unchanged) on P2 for images 64 and 66, T1 default command, with
  each file's `disasm.py --all` listing (`lab/trace/t11-look/`).
- **66 (mediatracker): no result.** `trace.py` runs containers as the
  workstation user; this image's entrypoint needs root and exited 1 before node
  started. T11 ran it as the image's user (root). Left as is: changing
  `trace.py` is outside the approved plan.
- **64 (trilium-cn), exit 139 as in T11.** QEMU translated two blocks in
  `better_sqlite3.node` (loaded at `0x43824000`), both in `frame_dummy`:
  1. `0xa6c8` to the end of `cbz r3` at `0xa6d2` (bytes `08b5 074b 074a 7b44
     9b58 2bb1`). The block ends at the branch.
  2. `0xa6e0`, the CBZ's target, 2 bytes (`bde8`): the first half of
     `ldmia.w sp!, {r3, lr}` (`e8bd 4008`).
  The next block is ARM code at `0x40862688`, then SIGSEGV at `0x31c`.
- **Reading, checked against the records:**
  - QEMU's arm1176 model executes CBZ (here taken, so r3 was 0, as
    `__register_frame_info` is not linked). ARM DDI 0100I A6.8 makes that
    encoding UNDEFINED on ARMv6, so the prediction in section 4 for P2 is met,
    and this is a gap in QEMU's arm1176 model.
  - QEMU then decodes `e8bd` alone as a 16-bit BLX suffix (top bits `11101`,
    H == 01, A7.1.17). The loader called the constructor with an ARM `blx r3`
    at `0x4086250c` (block at `0x40862508`: `ldr r3, [r6], #4`; `blx r3`), so
    LR = `0x40862510`. The BLX-suffix rule gives (LR + (0x0bd << 1)) AND ~3 =
    `0x40862688`, exactly the next block, in ARM state, inside the loader. Code
    run from there faults.
- So on P2 the fault is two instructions past where the real CPU should trap.
  Section 3a (P4 registers) checks the other side.

### 14:19 to 14:45: protocol 1.13.1 section 3a, fault registers on the Zero W

- `kernel.print-fatal-signals` set to 1 by the user (`sudo`), read back as 1;
  afterward set to 0 by the user and read back as 0 at 14:47:34Z, no
  containers left on the board. Images pulled from Docker Hub
  (`mirror.gcr.io` refused again) and removed after.
- **`2026-11-18-faultdiag-P4-2`** (14:19:50 to 14:38:26): image 64 T1, SIGILL;
  image 66 T1 **stopped at 30 s, no signal. My error:** `faultdiag.py`'s list
  cases took the controls' 30 s T1 limit from `run.py`, not T11's 60 s, which
  section 3 of the proposal states. In T11, 66 crashed at 30.2 to 34.5 s, so
  the run ended just before. Fixed (57f3b8f) while the setting was still 1, and
  66 was run again. Run 2's 66 record is kept and is not a result.
- **`2026-11-18-faultdiag-P4-3`** (14:39:02 to 14:44:59): image 66 T1, 60 s
  limit, SIGILL.
- **Both predictions (section 4) met:**

  | Image | Signal | ISA | PC | Expected low bits | r2 | r3 |
  |---|---|---|---|---|---|---|
  | 64 trilium-cn | 4 | Thumb | `b3ecd6d2` | `6d2` | `0000031c` | `00000000` |
  | 66 mediatracker | 4 | Thumb | `b132c712` | `712` | `00000310` | `00000000` |

  The PC is the `cbz r3` in `frame_dummy` of `better_sqlite3.node`. The
  registers show the five instructions before it ran: r2 holds exactly the
  literal loaded by `ldr r2, [pc, #28]` in each file (`0x31c` at `0xa6ec` in
  64's, `0x310` at `0xa72c` in 66's), and r3 is the loaded GOT entry, 0, that
  `cbz` tests. In 64, `0x31c` is also QEMU's SIGSEGV address on P2 (3b), which
  fits QEMU running on with r2 unchanged.
- **Conclusion for 64 and 66:** the real ARM1176 traps on CBZ, as ARM DDI 0100I
  A6.8 says it must. QEMU's arm1176 model executes CBZ, then decodes the next
  Thumb-2 halfword as a lone BLX suffix and crashes in the loader. The T11
  disagreement comes from QEMU, and the real CPU is right. Images whose flagged
  code starts with a 16-bit ARMv6T2 instruction can therefore be classed by
  QEMU arm1176 as SIGSEGV, not SIGILL. T11's tables are unchanged.

### Protocol 1.14 approved

- [proposals/secondary-1.14.md](proposals/secondary-1.14.md), draft d1a0c97,
  approved in chat ("Approve 1.14"), before any secondary CPU run. Version
  strings in the harness set to 1.14.
- **1.14 probes built** (`lab/probes-1.14/`, `make-probes.py`, same tools and
  flags as 1.13): `thumb-cbz-r0` (`b101`, SHA-256 `2d9508ea...`) and
  `thumb-it-r0` (`bf08`, `538b4103...`); both encodings match ARM DDI 0100I
  A6.8's UNDEFINED rows. Image `armv6study-probe:1.14`: list
  `sha256:acd7db36...`, arm/v6 manifest `sha256:2beb485a...`, config
  `sha256:57ae6694...`; saved as `lab/tools/images/armv6study-probe-1.14.tar.gz`
  (not committed; SHA-256 `e41427bb...`). Expected outcomes in
  `lab/probes-1.14/EXPECTED.md`, committed before any run.
- **14:56 to 15:02: section 3d, ARMv6K-only instructions in the controls**
  (`lab/sweep/v6k-scan-1.14.json`). Found in all five images, all ARM state.
  The `arm1136-r2` expectations are amended in the proposal (C2 now expected
  SIGILL, C4 no firm prediction), committed before any run. The scan's
  temporary images were not on the workstation before and were removed.
  Side note, not a result: these Alpine and Python builds use ARMv6K
  instructions (the ARM1176 is ARMv6KZ), so they would not run on a plain
  ARMv6 CPU either.

### 15:02 to 15:06: protocol 1.14 probes (section 3c) on P1 to P4

| Probe | P1 | P2 | P3 | P4 |
|---|---|---|---|---|
| `thumb-cbz-r0` | exit-1 x5 | exit-1 x5 | exit-1 x5 | **crash-sigill x5** |
| `thumb-it-r0` | exit-1 x5 | exit-1 x5 | exit-1 x5 | **crash-sigill x5** |

Runs `2026-11-18-probes114-P1-1`, `-P2-1`, `-P3-1`, `-P4-1`. Every cell as
expected (`lab/probes-1.14/EXPECTED.md`). The real ARM1176 traps on CBZ and IT
(UNDEFINED in ARMv6 Thumb, ARM DDI 0100I A6.8); QEMU 8.2.2 with
`QEMU_CPU=arm1176` runs both as ARMv6T2 instructions. With 1.13.1, this is the
second way QEMU arm1176 and the real CPU differ: QEMU traps some Thumb-2 code the
CPU runs (C1, C3), and runs some the CPU traps (CBZ, IT).

### 15:06 to 15:46: protocol 1.14, the secondary QEMU CPUs (sections 3a, 3b)

- One batch on the workstation (`logs/batch-secondary-1.14.log`, exit 0, no
  stop): controls, probes 1.5, 1.13, and 1.14 on `Q-arm1136-r2`, `Q-arm1136`,
  `Q-arm11mpcore`, `Q-cortex-a7`, 16 runs (`lab/runs/2026-11-18-*Q-*`).
- Scored by [`lab/tools/secondary-analyze.py`](tools/secondary-analyze.py),
  result [`lab/sweep/secondary-1.14.md`](sweep/secondary-1.14.md): **130 of 132
  cells as expected, 1 miss, 1 without a firm prediction.**
- **arm1136, arm11mpcore:** identical to P2 (QEMU arm1176) on every control and
  every probe, CBZ and IT included. So QEMU's differences from the real ARM1176
  (1.13, 1.13.1, 1.14 probes) belong to its ARMv6 decoder, not to the arm1176
  model: picking another ARMv6 model in QEMU does not avoid them.
- **cortex-a7:** identical to P1 on everything.
- **arm1136-r2:** SIGILL on every control case, including C2, C4 (no firm
  prediction), and C5, and on `ctl-v6k-clrex` as expected.
- **The miss, C5 T1 on arm1136-r2: expected exit 0, got SIGILL x5.** Look on P2
  (`lab/trace/secondary-1.14/`): the trap is `mrc p15, 0, r0, c13, c0, 3`, a
  read of TPIDRURO (user thread ID register), which musl uses for thread-local
  storage. In QEMU 8.2.2, TPIDRURO is in `v6k_cp_reginfo` (`target/arm/helper.c`
  line 2406), registered only for V6K cores (line 8308). My source read in the
  proposal covered the instruction decoder (`translate.c`) and not the
  coprocessor register tables, so it missed this. Every musl program starts by
  reading TPIDRURO, so on `arm1136-r2` these images trap at startup whatever
  else they contain. The C2 prediction came true, but probably for this reason,
  not the CPython one I gave. The records cannot tell the two apart, so the C2
  cells do not support that reasoning.
- So `arm1136-r2` (plain ARMv6, no V6K) cannot run these images at all, and
  tells nothing about ARMv7 code in them. The ARM1176 is ARMv6KZ and has
  TPIDRURO, and P4 runs C2, C4, and C5.

### Protocol 1.15 approved

- [proposals/build-1.15.md](proposals/build-1.15.md), draft 9326cbc, approved in
  chat ("Approve 1.15"), before any build. Version strings set to 1.15.
  `lab/build/Dockerfile` and `requirements.txt` committed as written in section
  3, before any build.

### T6, the build experiment (protocol 1.15)

- Builds (`lab/harness/t6.py build`, records in `lab/build/B1` to `B4`, start
  and finish times in each `build.json`): B1 to B3 on the workstation (36 to 53 s), B4
  natively on the Zero W (328.6 s, ready check first, build context removed
  after).
- **Every cell as expected** ([`lab/build/t6-results-1.15.md`](build/t6-results-1.15.md)):
  - B1 (QEMU default CPU): `uname -m` `armv7l`, pip installed the
    `musllinux_1_2_armv7l` wheel; `_speedups` is that wheel's file
    (`8c5ca523...`, v7, Thumb-2, VFPv3-D16). T2: ok on P1 and P3, SIGILL on P2,
    **SIGSEGV on the Zero W**, 5/5 each.
  - B2 (QEMU arm1176): `armv6l`, pip built the sdist; v6KZ, Thumb-1, VFPv2.
  - B3 (QEMU default, `PIP_NO_BINARY=markupsafe`): `armv7l`, sdist; v6KZ.
  - B4 (Zero W): `armv6l`, sdist; v6KZ.
  - B2, B3, B4: ok on P1 to P4 (exit 0, output `&lt;a&gt;`), 5/5 each. Their
    three modules have different bytes (`cc4c9e05...`, `f56cbd3f...`,
    `b2ca9afe...`) and the same attributes.
- **What it shows:** B1 against B2 changes only the CPU the build runs on, and
  that alone decides whether the image ships ARMv7 code: pip reads
  `uname -m`, which QEMU's default CPU reports as `armv7l`. B1 against B3: the
  same builder with source builds forced gives ARMv6 code. B4: a native build
  needs no settings. The mechanism inferred from T7 and C1 is now shown in a
  controlled build.
- **Tooling error, fixed before any counted run:** the first T2 pass refused
  B1 to B3 on the boards and B4 on the workstation. `t6.py` compared the image ID
  with the one recorded at build time, but Docker names a loaded image by
  a different digest on each machine (list digest on the workstation, config
  digest on the boards). Fixed (fcf0e63): any of the image's own digests from
  the saved tar is accepted, not the shared attestation entry. No run was made
  before the check, so no record is affected. The digests were added to each
  `build.json` afterward (`image_ids`).
- Cleanup: every `armv6study-t6` image removed from the workstation and both
  boards (`loaded-*.json` per build); no containers left. B4's build cache on
  the Zero W (143.5 MB, `docker system df`) and the base layers its build pulled
  are left in place, as the proposal said.

### Coder B's sheet reset (T12)

- At coder B's request ("reset my sheet for me so i can just start from
  scratch"), the 3 items coded so far (R004, R032, R071) were cleared from the
  sheet's storage. They were saved first, unread, to
  `lab/claims/coder-b-reset-backup/codes/` (export of the `codes` collection,
  versions 1, 1, 3), and are not used in any analysis. Coder B recodes all 40
  from the start, so R004's planned recode (it gained a source in 1.12.2) is
  covered.
- The sheet keeps a copy in the browser; its storage key was changed
  (`t12-codes` to `t12-codes-reset-2026-11-18`) so the old browser copy is not
  loaded again. No other change; republished at the same address (version 6).

### While coder B codes: outreach status and a first report draft

- **QEMU:** before drafting a report, I checked upstream: CBZ/CBNZ and IT were
  fixed on QEMU `master` (commits dated 2026-09-01, marked for stable) and are
  in v11.0.5 and v11.1.2 (2026-09-28). Not in any v10.2.x, not in
  `tonistiigi/binfmt:latest` (= `qemu-v10.2.3`), not in Ubuntu 24.04's 8.2.2.
  No report needed; recorded in `lab/outreach/qemu-cbz-it-status.md`.
- **libwebp:** report draft in `lab/outreach/libwebp-report-draft.md`, not sent;
  recipients still to be confirmed.
- **Report:** first full draft, `docs/report-draft.md`, from committed records
  only; T12 left as a placeholder. Analysis plan section 5's corrected estimate
  is **not computed**: its pre-registered floor is 30 on each side, and T11's
  clean side has 20 images.

### T12: coder A started

- Approved in chat ("Yes, start coder A"), after coder B's sheet reset and before
  coder B recoded anything, which protocol 1.12 section 7 allows ("in either
  order").
- Folder outside the repository with only the rubric, the sheet without groups,
  and the 527 fetched texts; hashes in `lab/claims/coder-a-folder.sha256`.
  Instruction: `lab/claims/coder-a-instruction.md`. Neither coder sees the
  other's codes.

### T12: coder A finished

- Session ended its turn; `codes.csv`: 345 rows, every id once, in sheet order,
  every value valid (checked here). SHA-256 `983f380dfeb6eb36456759c903a8e28596d4cfd0626e92fa0254945594d0014f`. Kept in coder A's folder,
  outside the repository, and **not opened by me or shown to coder B** until
  coder B is done (protocol 1.12 section 7). Only its hash is committed now.
- Folder check: every input file still matches `lab/claims/coder-a-folder.sha256`.
- Transcript audit (its JSONL, SHA-256 `d16b2a53d359c01c0684643bb2b2a315c1840354f87fd9767dd9fbad506c3b93`, kept): tool calls were 21 Bash,
  3 Read, and its own task list; every path was inside its folder or its own
  scratchpad; no web or other tool. How it worked: keyword searches over the
  texts (Raspberry Pi, Pi models, ARM, arm/v6 forms, BCM, ARM11), then reading
  the matched passages, not every text in full. Recorded as a method note for
  the agreement analysis.

### T12 analysis script, before any code is opened

- [`lab/tools/claims-analyze.py`](tools/claims-analyze.py) implements protocol
  1.12 section 6 as written; the rules it applies are spelled out in its
  header (unreadable items left out of kappa and of shares; linear weights
  1 - |i - j| / 3; Newcombe method 10). Checks the key against
  `config.json`'s hash before use. Tests in `tests/test_claims_analyze.py`
  (synthetic data, Newcombe's published example (a), a textbook 2x2 kappa,
  and hand-computed weighted kappa); all 40 tests in `tests/` pass. Committed
  before either coder's codes or the key were opened.

### Disclosure: decision and plan

- Decision in chat: "Contact maintainers first" (keep the README's promise).
  Plan and per-image facts in `lab/outreach/disclosure-plan.md`: 34 images
  confirmed broken on the Zero W, 26 owners. Scope, channel, and waiting time
  are still to be decided; nothing has been sent.
- Scope decided in chat ("All 34 confirmed"): every image confirmed broken on
  the Zero W in T11 (option B). Channel and waiting time still open.
- Channel decided in chat ("Public GitHub issues"). README's Disclosure
  section changed to match: maintainers of every image confirmed broken on the
  Zero W are "contacted directly, with a GitHub issue ... before the report
  names the image". Nothing opened yet.
- Disclosure checks: current-tag rescan of the 34 (31 still broken at their
  latest tag; 3 dropped arm/v6), existing-issue search, filing targets
  (`lab/outreach/disclosure-plan.md` section 6). Drafts generated from the
  records in `lab/outreach/disclosure-drafts.md`; every fix still marked "to
  verify"; nothing sent. A first rescan attempt did not run (my `python3 -I`
  dropped the module path); rerun with `scan.py`.
- Evidence inline (decision in chat, "Evidence inline"): drafts now come from
  `lab/outreach/make-drafts.py` (committed), with board and OS versions, the
  exact `docker run` command by digest, the build attribute to check, and a
  QEMU `arm1176` reproducer, asserted against the P2 records per image.
- Fix verification started (`lab/outreach/fix-verification.md`): build files
  read for all targets. Three first guesses were wrong: theohbrothers ship the
  upstream release binary (`GOARM` cannot fix it), nginx-ui's flagged files are
  s6-overlay's `arm` build, and HashiCorp's images copy the `GOARM=7` release
  binary (one message, not seven). The rest are open until each Dockerfile is
  read.
- Fix verification, second pass: Dockerfiles and build scripts read for every
  target; fixes now quote each project's own files. Go's cross-compiler default
  of `GOARM=7` checked in `go help environment`. Two more causes of the same
  kind as T6 found: xmrig's CMake and aria2's installer choose ARMv7 from the
  build machine's architecture, which QEMU's default CPU reports as `armv7l`.
  HashiCorp's 8 images merged into one message. 24 drafts; 4 points still to
  verify (`lab/outreach/fix-verification.md`). Nothing sent.
- The "to verify" points, checked: storj's release path builds `arm` binaries
  without `GOARM` (`scripts/build_linux.sh`, `build_components_linux.sh`);
  netbox-ssot's image comes from its Dockerfile's cross-compile, not
  goreleaser; NetAlertX's #1694 thread already found the capability cause, and
  the maintainer asked on 2026-09-25 about ARMv6 without hardware to test, so
  the comment answers that instead; HashiCorp's `actions-docker-build` labels
  `arm` images `linux/arm/v6` by default (`arm_version: "6"`) while the products
  build `GOARM=7`: one issue there. Boundary CE is archived with no fixes
  planned: no message. GitLab issues for alertmanager_matrix are open to read;
  the study owner opens that one by hand. 23 drafts; nothing sent.

### Protocol 1.16 approved

- [proposals/webp-bookworm-1.16.md](proposals/webp-bookworm-1.16.md), draft
  fdc785a, approved in chat ("Approve 1.16"). Version strings set to 1.16. Runs
  wait until the disclosure batch is sent.
- Protocol 1.16 preparation: `webp.py --environments` (board mode for T10's E
  images: ready check, load, ID check against the saved image's own digests, the
  E matrix without memory caps, removal). Images saved:
  `armv6study-webp-bookworm-1.9.tar.gz` (SHA-256 `ba2cb8c42f8c1cec...`) and
  `armv6study-webp-trixie-1.9.tar.gz` (`fd8fefa5af5bbf74...`); each contains the image ID
  recorded in `2026-11-17-webp-E-1`. Not run yet (after the disclosure batch).
- Disclosure drafts reworded on request ("make the solution a little clearer"):
  every issue now has **What's wrong**, **Why**, and **How to fix** sections,
  with the change as a code block where there is one. Facts unchanged.

### Disclosure sent (2026-11-18)

- Approved in chat ("Yes, send all"). `lab/outreach/send.py` posted the
  reviewed drafts from the study owner's account: 22 issues and 1 comment
  (NetAlertX #1694), links in `lab/outreach/sent.jsonl`. Publish date given in
  every message: 2026-12-18.
- **Not sent: certbot/certbot.** GitHub refused the API call ("does not have
  the correct permissions to execute `CreateIssue`"): the repository turns
  blank issues off and takes new issues only through its forms. The send
  script stopped at that error as designed, then sent the rest with certbot
  skipped.
- certbot: issues are limited to collaborators (seen on the form page). Posted
  instead, after a yes in chat ("Yes, post it"), as a Discussion in certbot's
  "Bugs" category with the same reviewed text:
  https://github.com/certbot/certbot/discussions/10831 (in `sent.jsonl`). All
  24 messages are now out.

### Upstream causes: Docker's Go cross-compilation guide

- docker/docs (f8d4abc33303), `content/manuals/build/building/multi-platform.md`
  and `bake/targets.md`: the Go example passes `GOOS`/`GOARCH` from
  `TARGETOS`/`TARGETARCH` and never `GOARM`, and only shows `linux/arm/v7`.
  That is the exact pattern in 9 of the projects messaged; Go's cross-compile
  default then gives ARMv7 for arm/v6. Docker's own `xx-go` (tonistiigi/xx
  b34e6596056f, `src/xx-go`) maps `TARGETVARIANT` v6 to `GOARM=6`, but the guide
  mentions `xx` only in a tip. Draft issue: `lab/outreach/docker-docs-draft.md`
  (not sent). That the guide is where these projects copied it from is a
  likely explanation, not shown.

### Protocol 1.17 approved

- [proposals/correction-1.17.md](proposals/correction-1.17.md) approved in chat
  ("Approve 1.17"), before the draw. Version strings set to 1.17. (The 1.16
  run already in progress records 1.16, set when it started.)
- **1.17 list drawn** (`validation.py extend`, seed 20261120):
  `lab/validation/t11-ext-list.json`, 60 images (A 30 flagged with a T2
  command, B 30 clean), 2,714 MiB compressed, 1 skipped over 300 MiB. Pools as
  in the proposal (126, 92, 268). Committed before any run.

### 19:18 to 20:08: protocol 1.16, T10's environments on the Zero W

- **`2026-11-18-webp-P4-2`** (`webp.py --environments`), 22 runs, exit 0. Both
  images loaded over SSH (1,112 s and 1,299 s), each board image ID one of the
  saved image's own digests, both removed after.
- **Every prediction met.** E-bookworm: `ok` 5/5 for W1 and W2 (reference
  MD5). E-trixie: `crash-sigill` 5/5 for both, the same as the native Trixie
  run (`2026-11-18-webp-P4-1`), so the container method matches the native
  system. E-trixie with `--force-c`: `ok` for both.
- **T10 is now shown on real hardware on both sides:** Bookworm's libwebp
  1.2.4 decodes on the ARM1176, and Trixie's 1.5.0 is killed by SIGILL.
- Note: `config.json`'s `tar_sha256` was left empty by the tool; the archives'
  SHA-256 are in the 1.16 preparation entry above.
- **First disclosure responses** (`lab/outreach/responses.md`): go2rtc fixed it
  as suggested (`GOARM="${TARGETVARIANT#v}"`, commit 9c63677) within about an
  hour; sabnzbd_exporter dropped `linux/arm/v6` (PR #36) and closed the issue.
  Neither is counted as fixed until the published image is rescanned.

### 19:39 to 20:57: protocol 1.17, extension list on P2

- **`2026-11-18-t11ext-P2-1`** (`batch.py P2:t11ext`), all 60 images, exit 0,
  no stop. A (30 flagged): T2 SIGILL for 23 images (115 runs), exit 0 for 5,
  infra for 2; T1 SIGILL for 14. B (30 clean): no SIGILL in any run. These P2
  outcomes are the per-image predictions for the P4 run (1.17 section 5).

### 01:40 (2026-11-19): go2rtc fix, board check written before running

- go2rtc's rebuilt `:master` (arm/v6 `sha256:ba88994470d8`) has a `GOARM=6`
  binary from the fix commit (static check, `responses.md`). Board check
  planned on P4 after the 1.17 run: same T1 and T2 as T11, list
  `lab/outreach/fixcheck-list.json` (`batch.py P4:fixcheck`). Expected: T1
  running, T2 exit 0, no CPU fault (before the fix: SIGILL in both).

### Upstream reports sent (2026-11-19)

- libwebp: raspberrypi/trixie-feedback#122 and a Debian bug (`libwebp7`,
  email to the BTS: #1154426). Upstream:
  issues.webmproject.org 587464232, filed by hand from the same text. Docker docs: docker/docs#26674 (Go example
  without `GOARM`). Texts: `lab/outreach/libwebp-report-draft.md`,
  `docker-docs-draft.md`. Before sending, one error was found and fixed: Debian
  switched libwebp to CMake in 1.3.2 (#1040972), not 1.5.0.
- **Error, Debian #1154426:** the Gmail connector rewrote `configure.ac` and
  `config.h.in` (and, in a test to the study owner's own inbox, ordinary URLs)
  into Google redirect links in both the text and HTML parts before sending.
  The GitHub and upstream copies are clean. The correction goes by hand from
  Gmail's own compose window, not through the connector.
- **Coder B sheet, R118:** at coder B's request (a mis-click), the level field
  was deleted from that one document; the "no linked source" flag was kept. No
  other document was read.

### T12: coder B finished, agreement before discussion

- Coder B's 40 exported from the sheet's storage to `lab/claims/coder-b-export/`
  (40 ids, the drawn ones, all valid). Coder A's `codes.csv` copied to
  `lab/claims/coder-a-codes.csv`; SHA-256 matches the one recorded at its end,
  and coder A's input files match `coder-a-folder.sha256`.
- `lab/claims/t12-agreement.md` (section 1 of claims-analyze.py, committed
  before any discussion and before the group results were looked at): unreadable
  40 of 40, level exact 37 of 39, kappa 0.914 unweighted and 0.946
  linear-weighted, disclaims 39 of 40. Disagreements: R118 (both unreadable; A
  also gave a level), R143 and R314 (A 1, B 2), R197 (disclaims flag).
- **Settled** (`lab/claims/settled.csv`): coder B deferred; all four settled by
  the rubric's wording (R143 1, R314 1, R197 2 with disclaims, R118
  unreadable), with coder B's readings recorded. Group results were opened only
  after this file was written.
- **Result** (`lab/claims/t12-analysis.md`): explicit arm/v6 claim (level 2 or
  3) in 18.1% of crashing repositories (21/116) against 29.6% of the rest
  (63/213); difference -11.5 points (95% CI -20.2 to -1.6). Against flagged-no-
  crash -14.0 (-24.9 to -2.8); against clean controls -8.6 (-19.7 to +2.4).
  With coder B's readings instead (R143 and R314 at 2, R197 without disclaims):
  -12.4 (-21.2 to -2.5), so the result does not depend on the settling.
- Reading: images that crash are not more likely to advertise ARMv6 support;
  if anything less. Most crashing images (77.6%) make no claim at all.

### 20:12 to 04:45 (2026-11-19): protocol 1.17, extension list on the Zero W

- **`2026-11-18-t11ext-P4-1`** (`batch.py P4:t11ext`), all 60 images, exit 0,
  no stop, no mixed outcomes. Analysis: `lab/validation/t11ext-analysis.md`
  (`lab/tools/t11ext-analyze.py`, plan 1.17 section 4).
- **PPV:** the flagged file faults on the board when loaded in 25 of 30 (83.3%,
  95% Wilson 66.4 to 92.7). **NPV:** no fault in 46 of 46 clean images (B 30,
  T11 G3 16; 92.3 to 100).
- **Corrected estimate (model-based):** 8.9% to 26.8% of the 1,685 tags,
  against the static 32.1%. The lower end counts only the 179 flagged tags
  testable by loading one file; the 17.9-point width is the flagged code that
  test cannot reach. With the intervals' ends: 7.1% to 35.0%.
- **P2 against P4:** 53 of 55 agree, kappa 0.926 (T11: 0.895). The
  prediction (every image) is **not met**: 19 `cyrilix/argocd` and 25
  `trollin/docker` fault on the board but never started on P2, where Docker
  refused them ("does not provide the specified platform (linux/arm/v6)",
  exit 125). That is the workstation's Docker, not QEMU disagreeing. Among
  images that ran on both, P2 and P4 agree on every one.
- 9 of the 23 images that fault on both get SIGSEGV on the board where P2
  gave SIGILL, as in T11.

### 04:49 to 05:00 (2026-11-19): go2rtc fix, board check

- **`2026-11-19-fixcheck-P4-1`** (`batch.py P4:fixcheck`), exit 0. T1 running
  (60 s limit) 5 of 5; T2 `go2rtc --version` exit 0 5 of 5 (prints
  `1.9.15+dev.9c63677`, the fix commit); no CPU fault. **Prediction met.**
  Before the fix both tests ended in SIGILL. go2rtc `:master` is fixed on real
  hardware; `:latest` is not rebuilt yet.

### 05:30 (2026-11-19): nginx-ui fix, board check written before running

- nginx-ui v3.0.6 (`uozi/nginx-ui:v3.0.6` = `latest`, arm/v6
  `sha256:2827a4000fa3`): static scan, the 127 s6-overlay files are no longer
  flagged; the same 3 Debian system libraries as before still are (not part of
  the report). Added to `lab/outreach/fixcheck-list.json` with its prediction
  (T1 error, exit 100 from s6-overlay's PID 1 check under `--init`; T2
  `execline exit 0` exit-0; no CPU fault), from runs under QEMU arm1176 on the
  workstation. Extra, once: the image's own start without `--init`, 60 s,
  expected running. go2rtc runs again as image 1 (a second replication).

### 05:34 to 05:53 (2026-11-19): fix checks on the Zero W

- **`2026-11-19-fixcheck-P4-2`** (`batch.py P4:fixcheck`), exit 0. **Every
  prediction met.** go2rtc `:master` again: T1 running 5/5, T2 exit 0 5/5.
  nginx-ui v3.0.6: T1 exit 100 5/5 (`s6-overlay-suexec: fatal: can only run as
  pid 1`), T2 `execline exit 0` exit 0 5/5, no CPU fault (before the fix: T1
  SIGILL 5/5).
- Extra, once (`extra-no-init.txt`): the image's own start without `--init`,
  still running at each 10 s check up to 60 s, nginx-ui logging normally.
  nginx-ui v3.0.6 is fixed on real hardware.

### Report second draft and reproducibility check (2026-11-19)

- `docs/report-draft.md` second draft, after reading the model studies
  (`docs/reporting-guides.md` section 2); checklist pass and merged
  references (`docs/report-checklist.md`).
- **Every generated table regenerated from a clean checkout** (scan results
  linked in, as they are not in git). Two were not reproducible from code:
  T8's exploratory section had been appended by hand, and T6's table had no
  committed script. Both are now produced by `intent-analyze.py` and the new
  `t6-analyze.py`, and both give the committed files byte for byte (T8 apart
  from one trailing newline). No number changed.
- libwebp upstream issue triaged (Assigned, P2, S2); no image rebuilt yet for
  go2rtc `:latest`, Storj, or sabnzbd.

### Build tools as an upstream lever (2026-11-19)

- Read BuildKit (3b8d1adceb5a) and tonistiigi/binfmt (e41434fefad6). BuildKit
  picks the emulator by architecture only, and binfmt's default `cpu-max-arm`
  patch makes 32-bit ARM emulation run as QEMU `max`, so every arm/v6 `RUN`
  sees `armv7l`. Raised before and closed as expected (docker/buildx#304,
  #329); no issue proposes that BuildKit set `QEMU_CPU` from the target
  variant. binfmt's release is QEMU 10.2.3 and `master` 11.0.2, both without
  the CBZ/IT fix.
- Two issue texts drafted, not sent: `lab/outreach/buildkit-qemu-cpu-draft.md`.

### 09:00 to 09:50 (2026-11-19): protocol 1.18, emulation checks

- Approved as 1.18 (cf70232). Results: `lab/emulation/results-1.18.md`.
  **All emulation cells as expected:** binfmt's QEMU 10.2.3 and 11.0.2 honor
  `QEMU_CPU=arm1176` despite `cpu-max-arm` (`armv6l`, Thumb-2 SIGILL) but run
  CBZ and IT; upstream 11.1.2 traps them, as the Zero W does.
- B5 (`ENV QEMU_CPU`) builds like B2, but **missed one prediction**: its
  module's bytes differ from B2's (pip's random build path is in the file;
  B2 to B4 differ from each other too). So T2 ran on P4 as pre-registered:
  ok 5/5.
- Outreach prep (not part of 1.18): minimal BuildKit reproducer on v0.35.0
  (`RUN uname -m` gives `armv7l`, with `QEMU_CPU=arm1176` `armv6l`), and
  binfmt's own Dockerfile built with QEMU v11.0.5: patches apply, and its
  `qemu-arm` traps CBZ and IT under `arm1176` (5/5). Details in
  `lab/outreach/buildkit-qemu-cpu-draft.md`, background section.

### 09:58 to 10:15 (2026-11-19): protocol 1.19, the BuildKit change

- Approved as 1.19 (de4fd6a). Results: `lab/emulation/results-1.19.md`.
  **Every prediction met.** With the patch, BuildKit gives arm/v6 steps
  `armv6l` (stock `armv7l`), leaves arm/v7 and amd64 alone, keeps a
  Dockerfile's own `QEMU_CPU`, and keeps it out of the image; the plain T6
  Dockerfile then builds markupsafe from source and runs on the Zero W 5/5,
  where stock BuildKit installs the ARMv7 wheel (B1's file). Unit test passes.
- binfmt issue re-checked against their repo: releases are manual with a
  `qemu_version` input, and 11.x dropped 32-bit hosts, so the draft now
  offers 11.0.5 or the three upstream commits as a patch on 10.2.x. Both
  built from their Dockerfile and probed (CBZ and IT SIGILL under `arm1176`,
  5/5; default unchanged; Alpine Python runs under both).
- Posted on the user's "Post both": tonistiigi/binfmt#372 and moby/buildkit#7447
  (10:23 UTC), bodies identical to the drafts. Re-checked first: BuildKit
  `master` moved 4 commits (b6c1c1a4c767), none in `solver/llbsolver/ops/`;
  binfmt unchanged; no new duplicates.

### 15:50 (2026-11-19): outreach check

- No new activity on any report: all 27 GitHub issues, certbot's discussion,
  the vals PR (#130, open), Debian #1154426 (only the two messages sent), and
  libwebp 587464232 (Assigned, P2, S2, no comments; no NEON fix on main at
  67b8deeacb09). BuildKit #7447 and binfmt #372: no comments or labels yet.
- No rebuilds: Docker Hub `:latest` for go2rtc, sabnzbd_exporter, and the four
  Storj images is unchanged from before their fixes, still with arm/v6.

### 18:15 (2026-11-19): outreach check

- vals-operator PR #130 (drops `linux/arm/v6`): approved by two maintainers
  (16:09 and 16:29 UTC), not merged yet.
- Nothing else new: the other GitHub issues, certbot's discussion, Debian
  #1154426, libwebp 587464232 (no fix on main at 67b8deeacb09), BuildKit #7447,
  and binfmt #372. Docker Hub `:latest` for go2rtc, sabnzbd_exporter, and the
  four Storj images: not rebuilt, still with arm/v6.
- 18:40: correction. PR #130 was merged at 18:14:35, during the check above,
  and the issue closed as completed. Release v0.13.0 (18:25); `:latest` is
  now v0.13.0 (index `sha256:cf1f8f2d6e17`), linux/amd64 and linux/arm64 only.
  Nothing to run on the board: the image no longer has an arm/v6 variant.

### 22:16 (2026-11-19): outreach check

- Nothing new since 18:40: no comments, labels, or events on any GitHub issue
  (the vals-operator close at 18:14 is the last), certbot's discussion, Debian
  #1154426, or libwebp 587464232 (no fix on main at 67b8deeacb09). Docker Hub
  `:latest` for go2rtc, sabnzbd_exporter, and the four Storj images: not
  rebuilt, still with arm/v6.

### 10:05 (2026-11-20): docker/docs PR found late

- docker/docs#26674 has had a linked PR since 2026-11-19 04:20: docker/docs#26675
  by an outside contributor, implementing the issue's suggestion; review
  requested, CI passing, not merged. Recorded in `outreach/responses.md`.
- Missed in the three checks on 2026-11-19: a linked PR appears only in an
  issue's timeline, not in its events, and does not change `updated_at`.
  Checks now also read each timeline for references by others; a full pass
  found nothing else new.

### 10:24 (2026-11-20): user reports, exploratory

- Hand-read T8's I4 issue matches for the 24 contacted projects. Only NetAlertX
  has self-reports of arm/v6 use: #527 (2024, ARMv6 image requested, run in
  production on Pi Zero W) and #1648 (2026, Pi Zero W; capability error also on
  x86, then a `python3 -m server` segfault not seen on a Pi 4; open, 31
  comments). Added to report 3.4 as exploratory; the crash was not reproduced.

### 20:55 (2026-11-20): certbot_dns_duckdns fixed as suggested

- Owner replied on #224, labeled it `bug`, and closed it; commit fe97de263ad0
  sets `PIP_NO_BINARY=charset-normalizer` on arm/v6, which covers both flagged
  files. Ships in v1.10.0, promised before 2026-12-18; owner asked for a board
  test then. `:latest` not rebuilt yet. Report counts now 7 of 24 acted, 5
  fixed as suggested, within two days (abstract, section 4, conclusion).

### 01:05 (2026-11-21): outreach check

- **libwebp fixed upstream.** 129bfbabbeab (2026-11-20 22:20, the assignee):
  CMake now defines `WEBP_HAVE_NEON_RTCD` on Linux when NEON needs
  `-mfpu=neon`, the fix the report suggested; issue 587464232 marked Fixed. On
  `main` only, no release; Debian #1154426 has no reply. Not built or run here.
  Report section 4 updated (also mentions docker/docs#26675).
- Nothing else new: no activity on any of the 27 GitHub reports (timelines
  read), certbot's discussion, or docker/docs#26675 (open). No retest-list
  image rebuilt; certbot_dns_duckdns still at v1.9.0, go2rtc at v1.9.15.

### 2026-11-21: protocol 1.20 (T13)

- Proposal committed as a draft (60b0248, `proposals/webpfix-1.20.md`) with
  the Dockerfile, `neon.py`, and harness `webpfix.py`; approved in chat ("Yes",
  in reply to "Do you approve protocol 1.20 as drafted?") before any build.
- Builds B (ef1ef5a8d2a9) and F (129bfbabbeab) in T10's Trixie root file
  system. Two harness errors of mine first, both before anything was built or
  copied: an uppercase Docker tag (cc3924b) and a missing output folder
  (0b1a38c). `config.h` as predicted (a1d96ec).
- Runs, all as predicted (`webp/results-1.20.md`): B reports NEON everywhere
  and is killed by SIGILL on P2 and on the Zero W (10 of 10 each); F reports
  NEON on P1 and the Zero 2 W, not on P2 or the Zero W, and decodes correctly
  everywhere (10 of 10 each). Boards: ready state OK, temporary folders
  removed. Report section 4, README, and responses updated.

### 01:25 (2026-11-21): two updates

- The user posted the approved T13 comment on libwebp 587464232 (#4, 01:20).
- certbot discussion #10831: first reply, from a non-maintainer, with CI
  advice; no maintainer response. Logged in `outreach/responses.md`.

### 21:35 (2026-11-21): outreach check

- Nothing new: no activity on any of the 27 GitHub reports (timelines read)
  since 01:00; certbot's discussion has only the non-maintainer reply;
  docker/docs#26675 open, unreviewed; Debian #1154426 unchanged; libwebp
  587464232 Fixed with 4 comments, newest tag still v1.6.0. No retest-list
  image rebuilt (certbot_dns_duckdns v1.9.0, go2rtc v1.9.15).

### 04:50 (2026-11-23): boards and outreach check

- Both boards read-only against their 2026-11-17 baselines (`inventory.sh`,
  output not kept): no package, kernel, or configuration change. Differences:
  a few networking kernel modules now loaded (`veth`, `xt_nat`, `xt_tcpudp`,
  `inet_diag`, `tcp_diag`) and 5 Docker images, the study's own tool images
  (probe 1.5, 1.13, 1.14, decode 1.5, bench 1.3). No containers or volumes;
  ready state OK on both.
- **certbot_dns_duckdns v1.10.0** released 2026-11-22 19:55 with the fix;
  static scan of its arm/v6 image clean (0 incompatible, before 2). Board
  check not run yet.
- Nothing else new: 27 GitHub reports (timelines), certbot's discussion,
  docker/docs#26675 (open), Debian #1154426, libwebp (newest tag v1.6.0). No
  other retest-list image rebuilt.
- 04:52: certbot_dns_duckdns v1.10.0 added to `outreach/fixcheck-list.json`;
  P2 run (`2026-11-23-fixcheck-P2-1`): T1 exit 1 5/5 (certbot's normal
  no-command message), T2 exit 0 5/5. P4 predictions written from it and
  committed (733838d) before the board run.
- **`2026-11-23-fixcheck-P4-1`** (`t11.py --platform P4 --fixcheck --start 3`,
  only the new image), ready state OK after 150 s of waiting for load:
  T1 exit 1 5/5, T2 exit 0 5/5, no CPU fault. **Prediction met.** Before the
  fix both were SIGSEGV on the Zero W. Report section 4 updated.
- 05:08: the user posted the approved board result on certbot_dns_duckdns#224
  (text identical to the draft). Removed from the retest list.
- Clean-up check: no study containers or processes on the workstation; both
  boards ready, no containers, no temporary folders, only the 5 study tool
  images. README status and disclosure line updated (a4f8753).

### 22:35 (2026-11-23): currency pass and plain-language summary

- Outreach check: nothing new since 05:10 (27 GitHub timelines, certbot's
  discussion, docker/docs#26675, Debian, libwebp tags, retest-list images).
- Brought up to date (851a119): report status line, abstract (libwebp fix),
  3.3.3 (pointer to the fix), section 4 line wrapping; links rechecked, 6 of 6
  return 200; `lab/webp/upstream-status.md` (fixed upstream, T13);
  `docs/release-plan.md` (done items marked, the 2026-12-18 rescan and summary
  update added).
- New `docs/summary.md`, a plain-language summary for non-specialist readers,
  every statement checked against the report; linked from the README. To be
  updated with the report until release.
- PDF renderings for private sharing: `lab/tools/make-pdf.py` in a pinned
  container (`lab/tools/Dockerfile.pdf`, run with `--network none`): title page
  (author, ORCID, commit, date, private-draft notice), running header, page
  numbers, Liberation Serif and Sans with DejaVu Sans Mono, all fonts
  embedded. The Markdown stays the source; PDFs are not committed. Report 11
  pages, summary 5, from c0f328a. Added to the release plan.
- Summary audited section by section against the report after the user found
  libwebp's Raspberry Pi OS and Debian side missing. Added: libwebp in
  Raspberry Pi OS itself and the Debian build change; the 34 confirmed broken
  images; 138 crashing under QEMU arm1176; clean images 46 of 46; Docker
  Official Images 5 of 41; Docker's Go example; QEMU's CBZ and IT fix and that
  binfmt's default lacks it; what developers can do (report section 5); limits
  (runtime-neutral, other build tools untested, 26 mislabeled tags, my own
  role). Three of my new statements went beyond the record and were corrected
  before commit. Report section 4: reply status as of 2026-11-23 (0186410).

## 2026-11-23: report context pass

- The user, reading the report, found that T3 to T13 and protocol numbers
  appeared without definition. Read the report start to finish as a newcomer.
- Added to section 2: how protocol versions work, and a table of T1 to T13
  with what each does and the amendment that added it. Defined "tier 1",
  "flagged", the crash signals, T7's clean controls, re-pushed copies, the
  claim rubric's levels, the 3.2.3 rates, UNPREDICTABLE, `frame_dummy`,
  binfmt, and `docker/setup-qemu-action`; "1.17 extension" now reads
  "extension (protocol 1.17)".
- Correction: section 2.3 said the scanner reads "the build attributes and the
  instructions" of each file. It reads only build attributes and Go build info
  (`armv6scan/elfarm.py` `armv6_verdict`); instructions are checked by the
  separate disassembly step (protocol section 7). 2.3 now says so and defines
  each verdict as the code does. The summary's matching line ("which chip
  vocabulary it uses") now says "which chip it was built for". No number changes.
- 3.4 (found while answering the user): "agreed on 37 of 39 levels" then "the
  4 disagreements" read as a contradiction, and "coder B's readings kept" was
  wrong (coder B deferred on all three real differences; B's readings are the
  sensitivity check). Now: 37 of 39 on level, 39 of 40 on the disclaims flag,
  and the four differing repositories named by kind (`t12-analysis.md`,
  `settled.csv`). No number changes.

## 2026-11-23: causes, related work, statement (after the user's full read)

- Checking the "main cause" claim against the data: the report called
  building under QEMU's default CPU the main cause, but by count Go built with
  GOARM=7 is the most common. New script `analysis/causes.py` (reuses
  analyze.py's loader, file filter, and T7 rule; totals match 541 and 138)
  writes `analysis/out/causes.md`: statically broken tags Go 106, wheel 60,
  both 0, other 375; T7 crashes Go 95, wheel 33, other 10. Exploratory, not
  pre-registered. Of the 34 board-confirmed images, 21 are Go and 7 wheels
  (disclosure-plan.md section 5). A first ad hoc count gave 140 crashes
  because it read every enriched file instead of analyze.py's set; the
  script gives 138.
- Report: abstract, new table at the top of 3.3, 3.3.2 (adds the record and
  the fix; nginx-ui's fix was an s6-overlay mapping, so only go2rtc and the
  two Storj projects are named as GOARM fixes), conclusion; summary's short
  version, QEMU section, and findings; README bullet.
- Related work: intro paragraph with five sources from docs/related-work.md
  (PEP 656, warehouse#3668, piwheels FAQ, Stack Overflow 66116587, moby#37647),
  links checked 2026-11-23 (Stack Overflow through its API; the page refuses
  scripts). The Stack Overflow answer gives QEMU_CPU=arm1176 but expects no
  harm, which is the gap the report fills. References renumbered.
- Added "Availability, funding, and competing interests": no outside funding
  (the user's words: they paid for hardware and the AI assistant).

## 2026-11-23: claim audit (with an independent review)

- At the user's request, after repeated read-throughs kept finding errors:
  a claim-by-claim audit of the report and summary
  (`docs/claim-audit.md`), plus a fresh AI session with no context from this
  conversation, read-only, asked to find anything wrong. It reported 49
  findings; I checked each against the records before changing anything.
- Clean-clone regeneration: every generated output identical, except the
  re-push row, which silently removed 0 tags when `cache/manifests/` (not in
  git) was absent. `analysis/analyze.py` now stops instead; the release plan
  ships the manifests (12 MB) with the data.
- Main corrections: RQ1's headline (516 tags, 30.6%, have ARMv7 code; 541
  includes 25 that are only mislabeled); the estimate is two model scenarios,
  not bounds; the pre-registered SIGILL-only T11 comparison is now reported;
  disclosure was by public issue, not private; the wheel cause is a pattern
  that fits QEMU's default CPU, not shown per image; an error I introduced
  earlier today in the re-push definition; "within two days" (one fix at
  48.7 h); T1's limit (30 s); B5's missed prediction; post-data analysis
  rules named. Full list with resolutions in the audit, section 10.
- Open for the user: how ph-intercept 1.5.4's bug was first noticed (the
  board shows SIGSEGV, not "Illegal instruction"); and 22 images the
  extension confirmed broken were never disclosed.
- Origin of the 1.5.4 bug (user, 2026-11-23): found by inspecting the image,
  not from a crash. Report, summary, and related-work.md corrected.
- Second disclosure round (user's decision: disclose now, no redaction):
  facts for the 22 extension images gathered from `t11ext-analysis.md`, the
  scan results, each project's build files, and current digests (2026-11-23:
  hcloud-exporter and python_in_bottle rebuilt since, jaedle/cleanup-docker
  dropped arm/v6). backrest's cause found in rclone's source: `selfupdate`
  checks the running CPU, so under QEMU's default CPU it fetches `arm-v7`.
  Drafts in `lab/outreach/disclosure-ext-drafts.md`; nothing sent.
- Second round narrowed with the user: only projects never contacted (the
  HashiCorp, certbot, and pi.alert images are covered by earlier reports to
  the same maintainers). Each remaining project checked 2026-11-23 for
  archived status, moved notices, maintainer activity, templates, and
  contributing rules: process-exporter (no commit since 2025-04, owner silent)
  and billimek/prometheus-speedtest-exporter (nothing since 2024-09, later
  issues unanswered) are dormant and not contacted; tdl's required bug form
  and backrest's bug template are followed. 9 issues to send.
- 2026-11-24 02:25 to 02:29 UTC: the user posted the 9 second-round issues
  (URLs in `sent.jsonl`; bodies checked to arrive with their digests). Report
  section 4, the summary, README, and responses.md updated.
- 2026-11-24 08:15 to 08:52 UTC: python_in_bottle (#4) fixed by the owner:
  reproduced under QEMU arm1176, PR #5 and #6 merged 08:23, `latest` and
  `gcc` rebuilt (arm/v6 `sha256:50f95d50ea0d5c2a410d222698e082607d4067396df8dae01a77e118e739e54c`).
  The owner asks for a hardware test. Added to the retest list.
- 09:45 to 09:50 UTC: fix check of python_in_bottle's rebuilt `latest`
  (arm/v6 `sha256:50f95d50ea0d...`), approved by the user ("Yes, run it").
  Static scan clean (0 incompatible, before 2). Predictions committed first
  (5d8e9c5). `2026-11-24-fixcheck-P2-1`: T1 exit 0 5/5, T2 exit 0 5/5.
  `2026-11-24-fixcheck-P4-1`, ready after 60 s: T1 exit 0 5/5, T2 exit 0 5/5,
  no CPU fault. **Prediction met.** Before the fix, P4 T2 was SIGSEGV 5/5.
  Image removed from the board (0 containers). Reply drafted, not sent.
- 09:54 to 10:00 UTC: the owner's suggested check, importing both
  `charset_normalizer.cd` and `.md`, run on the published image (same digest)
  at the user's request ("1"). Prediction committed first (bfbd73b).
  `2026-11-24-fixcheck-P2-2` and `-P4-2`: T1 exit 0 5/5, T2 exit 0 5/5 on
  both. **Prediction met.** Board left with 0 containers. Correction: the
  two prediction notes first gave estimated "added" times (09:30Z, 10:10Z);
  replaced with the commit times (09:45:50Z, 09:54:06Z), both before their
  runs.
- Claim check of today's additions (report section 4, summary, README),
  logged in `docs/claim-audit.md` section 8b. Counts recomputed from the
  records; three wording fixes (the "covered" group includes a deprecated
  image, the second board run is now cited, and the summary's categories and
  "same day"). Upstream states rechecked. No new PDFs (the user's call).
- 10:02 UTC: the user posted the approved board result on
  python_in_bottle#4 (text identical to the draft). Removed from the retest
  list.
- 12:25 UTC: open-web-calendar's owner replied on #1277: keeps arm/v6 on
  purpose and invites a pull request. Their `master` is now Python 3.14, where
  both lxml and charset-normalizer have `musllinux_1_2_armv7l` wheels.
- Protocol 1.21 (`proposals/owcfix-1.21.md`, T14): the proposed fix built as
  their CI builds it, a static check, and T1 to T3 on P2 and P4. Draft
  a90351c, approved by the user ("Approve 1.21") before any run.
- 16:45 to 17:38 UTC: protocol 1.21 run (`lab/owc/results-1.21.md`). Build F
  exit 0 (38 min; lxml from source). Static check: no ARMv7 code. T2 (lxml
  and charset-normalizer) ok 5/5 on P2 and on the Zero W: **the change works
  for its purpose.** T3 and P2's T1 failed 5/5 for another reason: pip took
  cryptography from piwheels as a glibc (Raspberry Pi OS) wheel, which cannot
  load on Alpine; section 1's facts missed that `abi3` wheel. The A criterion
  "no wheel tagged armv7l" was also wrong (wheels built from source get that
  tag under QEMU). P4's T1 "running" only means the workers had not finished
  booting at 60 s. Images removed from both machines.
- Protocol 1.22 (`proposals/owcfix-1.22.md`, T14): the pull request's full
  change (1.21's plus piwheels removed), built for amd64 (test check), arm/v6,
  and arm/v7, and run on P1 to P4 and the workstation. Draft 5544610, approved
  by the user ("Approve 1.22") before any build.
- 18:08 UTC: a certbot collaborator asked on discussion #10831 what the study
  is for and whether the crash belongs to charset-normalizer. Answering it
  showed the post's fix was wrong (certbot installs with uv). Every posted
  fix was then checked against its project's build files
  (`outreach/fix-audit-2026-11-24.md`): 4 wrong (certbot, qd,
  docker-crypto-miner, swarmpit), 1 incomplete (open-web-calendar), none
  corrected yet.
- 19:23 to 20:32 UTC: protocol 1.22 run (`lab/owc/results-1.22.md`). GX
  checked the tests (all ok), then G6 and G7 built in parallel (39 and 19
  min). No piwheels, no glibc-linked files, no ARMv7 code in G6. H, T2, and
  T3 ok 5/5 on P2 and the Zero W (G6) and on P1 and the Zero 2 W (G7):
  **every prediction met.** Images removed from all machines.
- 2026-11-24: with the user's OK, forked open-web-calendar to the study
  account and pushed branch `fix-arm-v6` (commit d0626be477c7, no-reply
  author): the tested 1.22 change, identical to `fix-1.22.patch`, plus the
  changelog line. Pull request not opened yet (the user opens it).
- 20:54 UTC: the user opened niccokunzmann/open-web-calendar#1279 from
  `fix-arm-v6` (head d0626be477c7). CI: `ruff` fails with 70 CPY001
  (missing copyright header) errors in Python files the pull request does not
  touch; it fails the same way on `master` 092437db (2026-11-17). Python tests
  and REUSE pass. The Docker build job runs only on `master` and tags, so CI
  does not build the images for a pull request.
- 21:02 to 21:04 UTC: the user posted the certbot reply (under the
  collaborator's comment; it says the study began with ph-intercept 1.5.4 and
  corrects the fix to uv's `UV_NO_BINARY_PACKAGE`) and edited qd #646,
  docker-crypto-miner #242, and swarmpit #15 with the corrected fixes. All
  four checked identical to the drafts. open-web-calendar#1279 CI finished:
  all tests and the docs build pass; only `ruff` fails, as on `master`.
- 2026-11-25 13:14 UTC: promhippie fixed both second-round reports (owner
  tboerger): hcloud_exporter ebc3511 and prometheus-hcloud-sd e4a1fd0 pass
  `GOARM=${TARGETVARIANT#v}` to the build; `latest` rebuilt; #598 and #695
  closed; next release 2026-11-30. The owner asks for a retry of `latest` on
  the Zero W. 16:45 UTC static scans of both rebuilt `latest` images: clean
  (0 incompatible, 1 mixed: musl's loader; before, the binary was
  incompatible). Board check not run (needs the user's yes).
- 16:47 UTC: fix check of both rebuilt promhippie `latest` images, approved
  by the user ("Yes, run it"). Predictions committed first (ad2f775).
  `2026-11-25-fixcheck-P2-1` (QEMU arm1176): hcloud-exporter T1 exit 1 5/5
  ("Missing required hcloud.token"), T2 exit 0 5/5 (`version ebc3511`);
  prometheus-hcloud-sd T1 exit 1 5/5 ("Missing any credentials"), T2 exit 0
  5/5 (`version e4a1fd0`). **Prediction met on P2.** Before the fix both
  were SIGILL on P2 and P4.
- 16:48 UTC: `2026-11-25-fixcheck-P4-1` stopped at the ready check before
  any run: the Zero W was not reachable (ssh "No route to host", ping 100%
  loss). Nothing ran on the board. Waiting for the board to be back.
- 17:04 UTC: the Zero W was back after the user restarted it (same OS,
  kernel, and Docker as the last run). `2026-11-25-fixcheck-P4-2`: ready
  after waiting for load, but both pulls failed: Docker Hub's anonymous pull
  limit for the network's address was used up (100 per hour, 0 left; the
  board pulls anonymously; mirror.gcr.io also answered 429). Nothing ran;
  board left with 0 containers. A wait-and-retry job saw 0 left from 17:12
  to 17:32 UTC and was stopped at the user's request. **Pending:** rerun
  `t11.py --platform P4 --fixcheck --start 6` once the limit allows (no
  change to the predictions, ad2f775), then draft replies to #598 and #695.
- Harness note: `snapshot()` saves ssh's error text, which names the board's
  address when it is unreachable; the 16:48 snapshots were redacted before
  push. Fixed at the user's request ("yes"): `Machine.run` (run.py) and
  `batch.ssh` replace the board's SSH target with `<board>` in all output.
  Tested: an unreachable TEST-NET host gives `connect to host <board>` in all
  6 snapshot errors; the real Zero W's snapshot is unchanged (1,121 lines, no
  replacements); 40 tests pass. Only output text changes, so no protocol
  change. webp.py and webpfix.py (finished T10 runs) keep their own ssh calls.
- 20:27 UTC: Docker Hub anonymous limit back to 100 of 100; board ready.
  `2026-11-25-fixcheck-P4-3` (Zero W), 20:28 to 20:38 UTC: hcloud-exporter
  T1 exit 1 5/5 ("Missing required hcloud.token"), T2 exit 0 5/5
  (`version ebc3511`); prometheus-hcloud-sd T1 exit 1 5/5 ("Missing any
  credentials"), T2 exit 0 5/5 (`version e4a1fd0`); 5.6 to 11.5 s per run;
  no CPU fault. **Prediction met.** Before the fix both were SIGILL 5/5 on
  the Zero W. Images removed (0 containers, 0 promhippie images,
  throttled=0x0). Replies drafted, not sent.
- 2026-11-25 21:05 UTC: faucet#4887 closed by maintainer gizmoguy:
  charset_normalizer comes from `requests`, via an optional `oslo.config`
  feature of `os-ken` that faucet doesn't use, so "not actually reachable"
  when faucet runs as intended. Image unchanged (arm/v6 `sha256:2c3aff4a…`,
  rescan: same 2 incompatible modules). But faucet's own CLI `fctl` ships in
  the image (`/usr/local/bin/fctl`; `faucet/fctl.py` line 29
  `import requests`). Check approved by the user ("Yes, test it");
  predictions committed first (c6ebd38). `2026-11-25-fixcheck-P2-2`: T1
  running 10/10; `fctl --help` SIGILL 5/5; `import requests` SIGILL 5/5.
  `2026-11-26-fixcheck-P4-1` (Zero W, 00:06 to 00:32 UTC): T1 running 10/10;
  `fctl --help` exit 139 (SIGSEGV) 5/5; `import requests` exit 139 5/5.
  **Prediction met.** So the daemon doesn't reach it, but `fctl` does.
  Board left with 0 containers, 0 faucet images. Reply drafted
  (`faucet-reply-draft.md`), not sent.
- The user posted the two promhippie board-result replies (23:52 UTC) and
  the faucet `fctl` reply (2026-11-26 00:39 UTC); all three checked
  identical to the drafts (the promhippie ones differ only in line wraps).
- 2026-11-26 16:55 UTC: wrtag#263 fixed by the owner (e8d39780383a, GOARM
  from TARGETVARIANT, the suggested fix), closed, "thanks!". Docker images
  are published only by a release (`release.yaml`, `build-docker` needs
  `release_created`); release PR #245 (0.35.0) is still open, so `latest` is
  unchanged (rescan: same arm/v6 digest, same 7 incompatible files). Added to
  the retest list. Note for the retest: 4 of the 7 are Alpine libraries
  (libdav1d, libtheora, libtheoradec, libtheoraenc), not from wrtag's build;
  libdav1d's ARMv7 code is behind runtime checks (T3, T4); libtheora is untested.
- 2026-11-26 22:26 UTC: faucet#4887, gizmoguy: `fctl` is "an internal
  undocumented testing script" end users aren't expected to run. Checked:
  faucet's docs never name `fctl` (code search hits in `docs/` are `ofctl`
  only); it is used by `tests/` and `clib/`. Correction: in chat on
  2026-11-25 I told the user `fctl` was documented in faucet's docs, which
  was not checked and is wrong; the posted reply did not say it. Outcome: not
  fixed, by design; the daemons don't reach the ARMv7 module. No reply needed.
- 2026-11-28: youtube-dl-server#424 fixed by the owner (PR #429, merged
  07:52 UTC): `QEMU_CPU=arm1176` exported for the pip step on v6 (not the
  `PIP_NO_BINARY` we suggested), plus a CI check for `armv7l` wheels.
  Rescan of the rebuilt `latest` (arm/v6 `sha256:9e04b6e1361a`): the 4 wheel
  modules are gone; the 4 remaining incompatible files are Alpine libraries
  (libdav1d, libtheora, libtheoradec, libtheoraenc). Correction: our issue
  said the flagged module was "one of 8 such files"; of the 8 incompatible
  files, 4 came from wheels and 4 were those Alpine libraries. The owner's PR
  states it correctly (four). Board check not run.
- go2rtc#2698 closed by the owner 2026-11-28 ("Fixed in master"). `latest`
  is still the old release (rescan: `go2rtc` incompatible); `master`
  (arm/v6 `sha256:af1c2290de97`) has only the same 4 Alpine libraries. Stays
  on the retest list for the next release.
- The same 4 Alpine libraries show in go2rtc, youtube-dl-server, and wrtag.
  libdav1d's ARMv7 code is behind runtime checks (T3, T4); libtheora has not
  been tested.
- 08:09 to 08:29 UTC: fix check of youtube-dl-server's rebuilt `latest`,
  approved by the user ("Yes, run it"); predictions committed first
  (263b0af). `2026-11-28-fixcheck-P2-1`: T1 running 5/5, T2 exit 0 5/5.
  `2026-11-28-fixcheck-P4-1` (Zero W): T1 running 5/5 (each run logged
  "Application startup complete" and a `/healthz` 200), T2 exit 0 5/5
  (`import charset_normalizer.cd, charset_normalizer.md, markupsafe,
  websockets`), no CPU fault. **Prediction met.** Before the fix, P4 T1 and
  T2 were SIGSEGV 5/5. Board left with 0 containers, 0 youtube-dl-server
  images. Reply drafted, not sent.
- 2026-11-28 19:49 UTC: gonic#758 closed by the owner ("thank you, fixed").
  The fix (565dc073a533, GOARM from TARGETVARIANT, as suggested) went in on
  2026-11-26, the same day as wrtag's. Rescan: `nightly` (arm/v6
  `sha256:8a1639dbe4fd`) no longer flags `gonic`, only the same 4 Alpine
  libraries; `latest` is the old release, unchanged. Added to the retest
  list. Board check not run.
- 19:56 to 20:08 UTC: fix check of gonic's `nightly` (arm/v6
  `sha256:8a1639dbe4fd`), at the user's request ("Check nightly now");
  predictions committed first (c08dfe9). `2026-11-28-fixcheck-P2-2`: T1
  exit 1 5/5 ("checking playlist directory: path does not exist"), T2 exit 0
  5/5 (`v0.23.0`). `2026-11-28-fixcheck-P4-2` (Zero W): the same, 5/5 each,
  no CPU fault. **Prediction met.** Before the fix both were SIGILL 5/5.
  Board left with 0 containers, 0 gonic images. Reply drafted, not sent.
- 20:09 UTC: the user posted the gonic board result (edited: the last
  sentence no longer mentions `latest` and the next release). The draft file
  now holds the posted text, checked identical.
- 2026-11-29: docker/docs#26674: sudo-bmitch (regclient and olareg's
  maintainer; author association CONTRIBUTOR here) asked whether `GOAMD64`
  should be added too; the PR author (kamrullab) offered
  `GOAMD64=${TARGETVARIANT#v}`. Checked with go1.27.4 in the local golang
  image (`lab/outreach/goamd64-check/`): `GOAMD64=2` builds silently as v1
  (records `GOAMD64=2`, keeps the runtime POPCNT check); only `v2` gives v2
  code. Cross-setting both variables built fine. Reply drafted, not sent.
  PR #26675 still open, not merged.
- 19:50 UTC: the user posted the GOAMD64 reply on docker/docs#26674 (opening
  words changed); the draft file holds the posted text, checked identical.
- 2026-11-29 20:46 UTC: go2rtc released v1.10.0 (owner comment on #2698).
  Rescan: `latest` = `1.10.0` (index `sha256:1908d097d174`, arm/v6
  `sha256:3ca3dbee8701`): `go2rtc` compatible; only the 4 Alpine libraries
  are flagged. Board check of `latest` not run.
- 20:56 and 21:04 UTC: sudo-bmitch fixed regclient#1149 (PR #1156) and
  olareg#276 (PR #279) and closed both, an hour after our GOAMD64 reply on
  docker/docs#26674. Both set `GOARM=${TARGETVARIANT#v}
  GOAMD64=${TARGETVARIANT}` (with the `v`). Their main builds publish `edge`;
  the reported `latest` and `alpine` tags change only on a release. Added
  both to the retest list.
- 21:08 to 21:25 UTC: fix check of go2rtc `latest` = v1.10.0 (arm/v6
  `sha256:3ca3dbee8701`), at the user's request ("Yes, run it"); predictions
  committed first (48f0c1c; the note text was repaired before any run after a
  shell quoting slip, the prediction fields were unchanged).
  `2026-11-29-fixcheck-P2-1` and `-P4-1` (Zero W): T1 running 5/5 (API on
  :1984 and RTSP on :8554 listening), T2 `go2rtc version 1.10.0 (e220416)
  linux/arm` 5/5, no CPU fault. **Prediction met.** Board left with 0
  containers, 0 go2rtc images. Removed from the retest list. Docs updated:
  11 of the first 24 acted (9 fixed, 2 dropped), 13 not acted.
- 2026-11-29 docs check: report section 4, abstract, summary, and README
  agree with `responses.md` (first round 11 of 24 acted: 9 fixed, 2 dropped;
  second round 4 of 9 fixed; 8 fixed images confirmed on the Zero W). Fixed a
  lowercase sentence start, two stale dates, the abstract count, and the
  retest note ("12 first-round projects with no reply"); added the GOAMD64
  check to the docker/docs sentence. Storj `gateway` and `linksharing`
  `latest` rescanned: still the old builds.
- 2026-11-30: Debian #1154426, the libwebp maintainer (Jeff Breidenbach)
  acknowledged and asked how urgent it is (user's mail, shown as a
  screenshot). Checked: newest upstream tag still v1.6.0 (129bfbabbeab not
  released); raspberrypi/trixie-feedback#122 open, no replies. Reply drafted
  for the user to send by hand (`debian-urgency-reply-draft.md`), not sent.
- 2026-11-30: the user sent the Debian urgency reply by hand (Reply all, so
  it goes to the bug too); text as in `debian-urgency-reply-draft.md`
  (checked claim by claim; upstream commit link resolves). Not yet in the
  bug log at 2026-12-01T02:24:29Z (the BTS can take a while).
- 2026-12-03 00:18 UTC: qd#646, a76yyyy (member, the image's maintainer):
  reproduced and fixed; asks for a Zero W retest of `dev` before cutting a
  release and moving `latest`. Fix: qd 98c0cc71c3a6 (`QEMU_CPU=arm1176` for
  the uv step and `--no-binary :all: --only-binary pycurl` on v6) and
  pycurl-docker 3240adb8086d (pycurl wheel tagged `musllinux_1_2_armv6l`).
  Rescan 00:22 UTC: `dev` (arm/v6 `sha256:8e61b1e42945`) clean, 0
  incompatible (before 13), with compiled modules for aiohttp, frozenlist,
  markupsafe, multidict, propcache, yarl, and pycurl; charset_normalizer has
  no compiled module. `qdtoday/qd` and `a76yyyy/qiandao` serve the same
  index digests; `latest` unchanged. Board-check predictions written as
  fix-check entry 13 before any run. Board check not run yet.
- 2026-12-03: the Debian urgency reply is now in the #1154426 bug log.
- 00:33 to 00:53 UTC: fix check of qd `dev` (arm/v6 `sha256:8e61b1e42945`),
  at the user's request ("Yes, run it"); predictions committed first
  (4c98849, 00:24:57 UTC). The note's written-at time read "00:40Z", an
  estimate; corrected in 7987bd1 after the P2 run, prediction fields
  unchanged. `2026-12-03-fixcheck-P2-1`: T1 running 5/5 ("Http Server
  started on 0.0.0.0:80" 27 to 29 s in; first written as "about 5 s", a
  misreading of the gap between two log lines, corrected 2026-12-03), T2 exit 0 5/5. `-P4-1` (Zero W,
  ready after 210 s): T1 running 5/5, T2 exit 0 5/5 (about 20 s each), no
  CPU fault. **Prediction met.** On the Zero W, T1's log shows only the two
  startup warnings within 60 s, no "Http Server started"; the old image
  crashed at about 45 s with the same two lines. So T1 shows no crash in
  60 s, not that the server finished starting. charset-normalizer 3.5.2's
  sdist builds pure Python unless `CHARSET_NORMALIZER_USE_CYTHON=1`
  (checked in its `setup.py` and `_build_hook/backend.py`).
- 2026-12-03 docs: report (status, abstract, section 4), summary, and README
  updated for qd (first round 12 of 24 acted: 10 fixed, 2 dropped; 9 fixed
  images run on the Zero W). Checked: raspberrypi/trixie-feedback#122,
  moby/buildkit#7447, tonistiigi/binfmt#372 open with no comments.
  docker/docs#26675 still not merged; its GOAMD64 commits (2026-11-29 17:57
  and 18:02, before our reply) use `${TARGETVARIANT#v}`, unchanged since.
- 00:57 to 01:48 UTC: qd `dev` startup check at the user's request ("run the
  tests properly"), plan and predictions committed first (be311f5,
  `lab/outreach/qdstart-plan.md`, `lab/harness/qdstart.py`).
  `2026-12-03-qdstart-P2-1` and `-P4-1`: `started-serving` 5/5 each
  (start line about 30 s in on P2, about 145 s on the Zero W; `GET /` 200;
  still running 60 s later), no CPU fault. **Prediction met.** Board left
  with 0 containers, the image removed. Report sentence updated.
- 07:16 UTC: the user posted the board result on qd#646
  (issuecomment-7370792717); text identical to `lab/outreach/qd-reply-draft.md`
  (checked). Waiting on a release and `latest` (retest list).

## 2026-12-06 (UTC)

- 06:07 UTC (edited 06:14): qd#646, a76yyyy: released tag `20261206`
  (release 05:52, commit 7ab6275e8959), `latest` moved to it; says all 67
  native modules report `Tag_CPU_arch: v6KZ`; asks for the 5-run Zero W check
  on `20261206`; issue closed as completed. Checked: `qdtoday/qd:20261206`,
  `:latest`, and `a76yyyy/qiandao` `latest` and `20261206` all serve index
  `sha256:f86f4df576cf`, arm/v6 `sha256:8d69556081a0`. That is a new build,
  not the tested `dev` arm/v6 `sha256:8e61b1e42945`: five commits since
  (15 dependency upgrades, cryptography declared, pycurl 2.0.6, a startup
  re-exec into `.venv`). Static scan: clean, 0 incompatible, 240 ELF files,
  all `v6KZ` (the musl loader `mixed`, as in every Alpine image). In
  site-packages 90 ELF files, all `v6KZ`: 67 modules plus 23 bundled
  libraries (`cryptography.libs` 3, `pycurl.libs` 20), so the maintainer's
  67 matches. Board check of `20261206` not run.
- 07:04 to 08:19 UTC: board check of qd `20261206` (the user's yes), plan,
  predictions, and fix-check entry 14 committed first (68386f8, 07:04:56;
  `lab/outreach/qd-release-plan.md`; `qdstart.py` gained `--entry`). The T2
  command was checked once on this index's amd64 image before the plan, for
  module names only. `2026-12-06-fixcheck-P2-1`, `-P4-1`: T1 running 5/5, T2
  exit-0 5/5. `2026-12-06-qdstart-P2-1`, `-P4-1`: started-serving 5/5 (start
  about 30 s on P2, about 145 s on the Zero W; `GET /` 200; still running 60 s
  later). **Prediction met.** Board left with 0 containers, image removed.
- 08:26 UTC: the user posted the release result on qd#646
  (issuecomment-7454380617); text identical to
  `lab/outreach/qd-release-reply-draft.md` (checked). qd is done.
- 20:11 UTC: backrest#1450 closed as completed by the owner, no comment;
  commit 791eba732652 on main is the suggested fix (skip `rclone selfupdate`
  when `TARGETVARIANT` is v6). Images are pushed only on a tagged release
  (last v1.14.1, 2026-07-12), so `latest` is unchanged; added to the retest
  list. Check under QEMU arm1176 (workstation, not a board run): Alpine
  3.25.0's `rclone-1.76.0-r0` for arm/v6 runs, build info `GOARM=6`
  (`armv6scan.elfarm`): compatible. Second round: 5 of 9 fixed. Report,
  summary, and README updated.

## 2026-12-08 (UTC)

- 21:15 UTC: trixie-feedback#122, jumaka (association NONE, not Raspberry Pi
  staff): had reproduced the crash before finding the issue; libwebp rebuilt
  with configure/make on a Pi Zero W, no SIGILL. Consistent with the cause
  (autotools sets `WEBP_HAVE_NEON_RTCD`). Still no reply from Raspberry Pi;
  libwebp has no release with the fix (newest tag v1.6.0). Report sentence
  added.

## 2026-12-12 (UTC)

- The user's trixie-feedback#122 reply was posted 2026-12-09 05:15 UTC
  (issuecomment-7541178108); text as drafted except the opener ("Thanks for
  confirming 👍"); the draft file now holds the posted text. No Raspberry Pi
  reply.
- 10:09 UTC: docker/docs#26674, kamrullab (the PR author) agreed; PR #26675
  now uses `GOAMD64=${TARGETVARIANT}` in both examples (44ee2cf13c90,
  e931ad40a7a3) and explains the `v`. Diff checked. The combined line built
  offline for every platform variant (`goamd64-check/README.md`). Not merged,
  review required. Report sentence updated.
- 11:00 UTC: the user posted the combined-line results on docker/docs#26674
  (issuecomment-7650370755); text identical to
  `lab/outreach/docker-docs-final-reply-draft.md` (checked).
- Sweep of all 39 threads (activity since 2026-11-29), Debian, libwebp, and
  the retest list. New and not yet recorded: backrest released v1.15.0
  (2026-12-10) and v1.15.1 (2026-12-11, with the fix); regclient v0.12.0
  (2026-12-03, with the fix). Both `latest` images scan clean, every Go
  binary `GOARM=6`; board not run. justinhohner/photoframe#23 (2026-12-05)
  cross-referenced trixie-feedback#122: an independent project hit the
  libwebp SIGILL on a Pi Zero W (Pillow, Raspbian's libwebp 1.5.0-0.1) and
  fixed it by rebuilding libwebp with run-time NEON detection (PR #27,
  2026-12-06). Debian #1154426: no message since our 2026-11-30 answer;
  libwebp still 1.5.0-0.1 in Trixie, 1.6.0-0.1 newest. libwebp: no release
  after v1.6.0. BuildKit #7447, binfmt #372, certbot #10831, NetAlertX
  #1694, open-web-calendar #1279, tdl, swarmpit, and the first-round
  projects with no reply: no new activity. gonic, wrtag, olareg, and both
  storj images unchanged.
- 23:54 (2026-12-12) to 00:20 UTC: board check of regsync v0.12.0 and
  backrest v1.15.1 (the user's yes), fix-check entries 15 and 16 committed
  first (4353841, 23:54:39). Commands checked once on the amd64 images
  before, for behavior only. `2026-12-12-fixcheck-P2-1`,
  `2026-12-13-fixcheck-P4-1`: regsync T1 exit-0 and T2 exit-0, backrest T1
  running and T2 (`rclone --version`) exit-0, 5/5 each on both platforms.
  **Predictions met.** Zero W left with 0 containers. Fixed images confirmed
  on the Zero W: 11 projects. Report, summary, and README updated.
- The user chose to post only the backrest result; no comment on
  regclient#1149 (its draft removed).
- The user then chose to post both; regclient#1149 draft restored unchanged.
- 00:25 UTC: the user posted the backrest result on backrest#1450
  (issuecomment-7662782207); text identical to
  `lab/outreach/backrest-release-reply-draft.md` (checked). No regclient
  comment after all (closed two weeks earlier; the user's choice); draft
  removed.

## 2026-12-14 (UTC)

- Sweep since 2026-12-12 11:00 UTC: no new activity on any of the 40
  threads; Debian #1154426 still 4 messages, Trixie libwebp 1.5.0-0.1;
  libwebp no release after v1.6.0; storj x2, gonic, olareg, wrtag images
  unchanged (no new releases).

## 2026-12-15 (UTC)

- 21:34 UTC: ownfoil#409, a1ex4 (owner): fixed on `develop` (eb4ce442bfdc,
  18:03): pip under `QEMU_CPU=arm1176` on arm/v6, Pillow's libraries kept,
  a CI smoke-test stage under arm1176; asks for a board test of
  `develop-arm` (arm/v6 `sha256:3f2ac8a2d8c8`); the issue closes with the
  next release. Static scan of `develop-arm` (index `sha256:66ea14ba5778`):
  clean, all 56 site-packages ELF files `v6KZ`; charset_normalizer pure
  Python. First round: 13 of 24 acted. Board not run.
- 22:53 to 23:14 UTC: board check of ownfoil `develop-arm` (the user's yes),
  fix-check entry 17 committed first (6e08798, 22:53:32; commands checked
  once on the amd64 image before, for behavior only).
  `2026-12-15-fixcheck-P2-1`, `-P4-1`: T1 running 5/5, T2 exit-0 5/5 on both,
  T2 output identical to amd64. **Prediction met.** On the Zero W, gunicorn
  logged "Listening at" 55.0 to 56.3 s after start in runs 2 to 5; run 1
  (first, cold) had not reached it at 60 s. Zero W left with 0 containers.
  First round: 13 of 24 acted (11 fixed, 2 dropped); 12 fixed projects run
  on the Zero W. Report, summary, README updated.

## 2026-12-16 (UTC)

- 01:36 UTC: the user posted the ownfoil board result on #409
  (issuecomment-7755975063), with one sentence added to the opener; the
  rest identical to the draft (checked). `lab/outreach/ownfoil-reply-draft.md`
  now holds the posted text.

## 2026-12-17 (UTC)

- Sweep since 2026-12-16 01:36 UTC: no new activity on any of the 43
  threads; Debian #1154426 still 4 messages, Trixie libwebp 1.5.0-0.1;
  libwebp no tag after v1.6.0; no new releases for the retest list.
- Pre-release audit (the user asked for "a good, deep check of everything"):
  four independent reviewers (fresh AI sessions, given the files, not my
  conclusions): the report in two halves, the summary/README/metadata, and a
  clean-clone regeneration. Every finding was checked against its record
  before a change. Regeneration: all outputs identical offline, 40 of 40 tests
  (`docs/claim-audit.md` section 1). Privacy: no private pattern in the tree,
  in any added line of the history, or in compressed files; commits use the
  no-reply address.
- Corrected after checking the records:
  - 29 of the 34 first-round images were reported, not 34 (the other 5:
    three without arm/v6 at their current tag, two Boundary, archived;
    `disclosure-drafts.md`). The report named two unreported ones
    (trilium-cn, mediatracker) while saying it named none; now stated.
  - `go-hass-agent:latest` is mislabeled (x86-64 userland) but its 32-bit ARM
    entrypoint crashes under arm1176 in T7 (5 of 5, runs on P1), so it is among
    the 138; "the 26 mislabeled tags cannot be tested" was wrong (also in
    `analyze.py`'s text, now counted).
  - Wheel numbers: 512 counts wheel tags on files, not files; 567 incompatible
    wheel files, 42 distribution versions.
  - Four T11 clean controls could not be compared, not one.
  - SIGBUS and SIGTRAP never occurred; protocol range is 1.22 with T14;
    abstract count 13 by 2026-12-15; summary said Debian had not replied (it
    had, 2026-11-30); faucet's reply covered faucet, not gauge; the BuildKit
    claim narrowed to what B7 shows; several smaller wordings.
  - AI use: the assistant posted the 24 first-round reports and five upstream
    reports (one by email) through the owner's GitHub CLI login and Gmail
    connection, after approval of each text (`sent.jsonl` lines 1 to 30
    except 28); the owner filed the libwebp report and posted everything
    from 2026-11-21 on. The report and `docs/ai-use.md` had said the
    assistant ran nothing needing credentials.
- Summary's Docker docs claim checked against
  https://docs.docker.com/build/building/multi-platform/ (accessed 2026-12-17):
  under "QEMU" it calls emulation "the easiest way to get started", says
  Docker Desktop needs no configuration for it, and suggests native nodes or
  cross-compilation where possible.
- Release: `.zenodo.json` removed (the record is made by hand, so the file
  was unused and listed only MIT); README license section names code
  anywhere as MIT; `make-pdf.py --doi` for the release title page (copyright,
  licenses, DOI); a release-day runbook.
- Working files about writing and releasing, not the study itself
  (`docs/report-plan.md`, `docs/release-plan.md`), taken out of the
  repository; they remain in its history.

## 2026-12-18 (UTC)

- Second pre-release review (the user wanted to make sure nothing published
  overstates the records): a fresh AI session with Anthropic's Data plugin
  (`statistical-analysis`, `validate-data`), read-only, local files only, no
  connectors. It recomputed the counts from `results/` and found them
  consistent: 1,685 tags, no duplicates; 99, 541, and 26 as reported; by
  arm/v6 digest 461 of 1,434 (32.1%), the same as by tag; the scenarios,
  their interval ends, and the T12 rates reproduce. It made 12 wording
  findings. Each was checked against its record before any change: 10
  confirmed, 2 opinion.
- Changed (wording only, no number changed; `docs/report-draft.md`,
  `docs/summary.md`):
  - The 8.9% to 26.8% outcome is a flagged file killed by a CPU fault when
    loaded (T2), not failure in use. In group A, T1 crashed on P4 in 15 of 30,
    and of the 10 that crashed only under T2, 8 ran or exited 0
    (`t11ext-analysis.md` section 5). The abstract, 3.2.3, the conclusion, and
    the summary now say "crashes when it is loaded"; 3.2.3 defines the
    outcome; section 6 adds that a file that crashes when loaded may never
    be loaded in use (faucet).
  - Summary: crashing projects claim support less than flagged non-crashing
    ones (18% against 32%); against clean ones (27%) not clear, as the report
    already said. RQ4 sentences say repositories, not images.
  - Summary: "the scan rarely misses" became startup-only, 46 of 46 (92.3 to
    100). The Debian switch is stated as what the record shows (CMake did not
    turn the check on).
  - 3.2.3: the 26 mislabeled tags were left out of the draws, not the
    estimate; the upper scenario includes them.
  - "Copied" platform lists became "shared": identical lists show sharing,
    not copying (`lab/proposals/claims-1.12.md` left as committed).
  - Downloads are per project; 29.6% is the other two sampled groups together.
  - Fixes not yet confirmed in a released image are marked, with no known
    release date: storj (2), olareg, gonic `latest`, ownfoil `latest`
    (`responses.md`, "Retest when released"); wrtag already was. The
    summary's disclosure section is dated.
  - Summary's short version (the user's wording choice): names libwebp and
    WebP instead of "certain images" (an ambiguous word in a study about
    container images), and says the fix has not reached Raspberry Pi OS
    (sweep 2026-12-17: Trixie still 1.5.0-0.1, no libwebp tag after v1.6.0).
- The user reviewed the changes and read the full report and summary before
  this commit, and approved both in full (2026-12-18), the summary including
  the libwebp sentence. Release-day decisions recorded in the runbook: drop
  the report's Status paragraph; add the author's name under the title.
- Publish-readiness check of every tracked file (9,739) and commit (372):
  privacy patterns over the tree, compressed files, and commit metadata, no
  match; no co-author lines; no broken relative links. Fixed: the README's
  garbled opening sentence; six outreach files that still said "not sent"
  for texts that were sent (`disclosure-drafts.md` and its generator
  `make-drafts.py`, `disclosure-plan.md`, `docker-docs-draft.md`,
  `libwebp-report-draft.md`, `certbot-reply-draft.md`, `owc-pr-draft.md`;
  dates from `sent.jsonl` and the notebook); a historical note on `PLAN.md`;
  a notebook header line on who "I" and "the user" are; the AI reviews in
  `docs/ai-use.md`; NetAlertX's stale to-do in `responses.md`; a README for
  `lab/outreach/edits-2026-11-24/`. Removed `tools/status.sh` (a
  dashboard for running the study: scan progress, Docker Hub allowance,
  boards; not evidence and used by nothing; it remains in the history).
  Everything else kept: it is evidence (run records, predictions,
  protocols, the texts that were sent) or code that other code or the
  README uses. The user reviewed these changes and approved them
  (2026-12-18).
- Not changed: "(second draft)" and the status lines (runbook step 2); the
  heading order in `analysis/out/tier1-analysis.md` (follows the analysis
  plan's numbers). 40 of 40 tests; privacy check ok.
- Release-day sweep (runbook step 1), since the 2026-12-17 sweep: the 38
  GitHub issues and pull requests, certbot discussion #10831, Debian
  #1154426, and libwebp. One new event: 2026-12-18 00:58 UTC, a binfmt
  collaborator (crazy-max) opened tonistiigi/binfmt#379, "update qemu to
  11.1.4", which says it closes #372 (not merged). Otherwise no new activity.
  Debian #1154426 still 4 messages; libwebp 1.5.0-0.1 in Debian Trixie and
  in Raspbian's Trixie archive; no libwebp tag after v1.6.0. Not checked: the
  libwebp tracker itself (issues.webmproject.org needs a browser).
- Release-day rescan, read-only, scanner 0.3.0, 2026-12-18 08:59 to
  09:03 UTC: 43 refs (every reported image ref, plus netalertx `latest`,
  Storj `authservice` and `gateway-mt`, and `qdtoday/qd:latest`); table in
  `lab/outreach/rescan-2026-12-18.tsv`. The saved Docker Hub token was
  refused (HTTP 401 on all 32 Docker Hub refs), so those were rescanned
  without a login (public images, same data). Results: every fix confirmed
  earlier still holds (regsync, backrest, qd, python_in_bottle,
  hcloud-exporter, certbot_dns_duckdns clean; vals-operator has no arm/v6).
  The fixes not yet released are unchanged: Storj (all four images), olareg
  `alpine`, gonic and wrtag `latest`, ownfoil `latest`. go2rtc, nginx-ui, and
  youtube-dl-server have new builds whose only flagged files are distribution
  libraries (libdav1d, libtheora, libde265, libatomic), as before; their
  fixes stand. sabnzbd_exporter dropped arm/v6 from its build, but its
  `latest` is unchanged and still has arm/v6 (2 incompatible files). Every
  project that has not acted is still broken. No count changes: 13 of 24
  acted (11 fixed, 2 dropped), 5 of 9 second-round projects fixed.
- 2026-12-18 18:56 UTC (seen when the user linked the event): tonistiigi
  merged binfmt#379 (merge commit 8404c75d9590) and closed #372 as completed,
  no comment. No binfmt release yet (the last are v10.2.3, 2026-06-08); the
  image builds for the merge commit were still running. Report section 4,
  its recommendations, and `responses.md` now say merged, not released.
- Updated to 2026-12-18: report section 4 (binfmt#379, sabnzbd_exporter's
  `latest`, counts dated 2026-12-18), the summary (date, the unpublished
  drop), the README counts, and `responses.md`.
- Final text (runbook step 2, decided by the user): the report's title has no
  "(second draft)", its Status paragraph is gone, and the author's name is
  under the title (`make-pdf.py` strips it from the PDF body, since the title
  page has it); the summary's draft status line is gone; the README status
  says released, version 1.0.0, and links say "report". Not committed;
  waiting for the user's review.
- The user decided to rename `docs/report-draft.md` to `docs/report.md` for
  the release; links in the README, the summary, the claim audit, the report
  checklist, and the PDF tools now point to the new name. Earlier notebook
  entries keep the old name, as it was then.
- 2026-12-19 (UTC; 2026-12-18 in the user's time zone): the user reserved the
  Zenodo DOI 10.5281/zenodo.25404219 (runbook step 3). It is now in
  `CITATION.cff` (version 1.0.0, released 2026-12-18), the README's "Citing",
  and the report's Availability section. The release date is 2026-12-18, the
  user's date.
- Release data (runbook step 8), 2026-12-19 UTC. The privacy review of
  2026-11-18 was repeated on every file going to Zenodo (`results/`,
  `data/raw/`, `cache/manifests/`, `cache/claims/key.json`, and the 20 lab
  image archives), decompressing each: no home path, no token. The private
  pattern list matched in two files, both on the common private-network
  address prefix in other people's public text: Docker Hub descriptions (an
  OpenWrt image's default login address, daemonless/reverse-proxy's example
  address) and example lines in the T6 b4 image (OpenSSL's sample config, the
  docs of pip's bundled `requests` and `rich`). Nothing of mine.
- `data/raw/hub-responses.jsonl.gz` (SHA-256 00c60dc326cf..., last written
  2026-11-17 02:56 UTC) is damaged: an interrupted collection run left its
  third gzip member truncated, and the resumed run appended a fourth, so
  gzip stops at the break. The 2026-11-18 review read it the same way and so
  did not scan past the break. Decoded member by member, all four give
  complete records: 42,495 lines, every one valid JSON, none partial. The
  scanner's resume read only the records before the break and fetched the
  rest again, so the results are not affected. Zenodo gets a repaired copy
  (the same 42,495 lines in the same order, recompressed; SHA-256
  1d6b88e6e74e...), the user's choice; the original stays local. The cause,
  appending to a gzip file after a truncated member, is left in the code as
  it ran (`armv6scan/candidates.py`).
- Published on GitHub (runbook step 9, with the user's yes), 2026-12-19 about
  04:10 UTC: public repository m00grin/armv6-image-study, `main` and tag
  `v1.0.0` (176d043) pushed, release v1.0.0 with the two PDFs and the DOI in
  its notes. No webhooks, so Zenodo makes no second record.
- Published on Zenodo by the user (runbook step 10), 2026-12-19 UTC
  (2026-12-18 in the user's time zone): record 25404219, doi
  10.5281/zenodo.25404219 (all versions: 10.5281/zenodo.25404218),
  publication date 2026-12-18, version 1.0.0, Publication / Report, CC BY 4.0
  and MIT. The 8 files' MD5 checksums on Zenodo match the local copies, and
  both DOIs resolve. GitHub shows "Cite this repository" from `CITATION.cff`.
- 2026-12-19 UTC: testing is over. The user removed the workstation package
  holds set 2026-11-17 02:38 (docker-ce, docker-ce-cli, containerd.io,
  qemu-user-static, binfmt-support); `apt-mark showhold` is empty. The boards
  had no holds (their freeze was a rule, not a setting) and ran no
  containers; the user will wipe both.
