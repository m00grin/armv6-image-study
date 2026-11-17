# Proposal for protocol 1.8: offline scan of Raspberry Pi OS images (T9)

**Status: approved 2026-11-17 as protocol 1.8**, together with both downloads
(approval in chat: "Approve both"). Written and committed (30c0a7e) before
either image was downloaded.

## 1. Why

Raspberry Pi OS (32-bit) is built for ARMv6, so its packages are the known-good
corpus for this study: if they carry ARMv7 code, Pi Zero users have the problem
outside containers too. Gap review A8 scanned one live system (zero2w, Trixie,
after `apt upgrade` and the `docker.io` install): about 2,050 runnable files, 4
flagged, all crypto libraries with runtime dispatch. That leaves two questions:

1. Does the older release, Bookworm (still offered as "Legacy" and still in use on
   many Zero boards), have any real ARMv7 leaks?
2. Does the pristine Trixie image match the live zero2w scan, or did the upgrade
   and the extra packages change the result?

Board tests stay on Trixie only (protocol section 2): the host OS supplies the
kernel and Docker, not the code that crashes, and neither kernel emulates ARMv7
instructions.

## 2. Images

From Raspberry Pi's download server, newest release in each folder on
2026-11-17 (listing checked before writing this):

| Release | File | Size (bytes) | Published SHA-256 |
|---|---|---|---|
| Bookworm (Debian 12) | `raspios_oldstable_lite_armhf-2026-10-06/2026-10-06-raspios-bookworm-armhf-lite.img.xz` | 520,503,180 | `6332f7a2...9044dd` |
| Trixie (Debian 13) | `raspios_lite_armhf-2026-10-06/2026-10-06-raspios-trixie-armhf-lite.img.xz` | 569,747,828 | `2c302771...2e1632` |

The Trixie file is the same release flashed on zero2w (HARDWARE-SETUP section 1).
Each download is checked against the published SHA-256 (fetched from the same
server, so this checks transfer, not origin; the `.sig` files are kept but not
verified, which is reported as a limit). Images are kept under `cache/` (not
committed); the file names, sizes, and hashes go in the run record.

## 3. Method (T9)

- Decompress with `xz -dk`; read the partition table with `sfdisk --json`; read
  the root (ext4) partition straight from the image file with `debugfs -R
  "rdump ..."` into a scratch directory. No mounting, no root, nothing is booted
  or run.
- Scan with `armv6scan.scanfs` (the tool used for zero2w), same rules as the
  enrichment (only runnable ELF types count, `/firmware/` paths excluded):
  - **primary:** `usr` and `opt`, as in the zero2w scan, so the three results
    compare directly;
  - **secondary:** the whole root file system.
- Each flagged file is mapped to its Debian package through
  `var/lib/dpkg/info/*.list` in the same image, and its package version from
  `var/lib/dpkg/status`.
- Each flagged file is disassembled with `lab/tools/disasm.py`, and classed as
  **runtime dispatch** (the ARMv7 or NEON code sits behind a CPU feature check, as
  in the 4 zero2w files) or **unconditional**. The class is decided from the code,
  and the evidence (function names, the check found) is recorded per file.
  Unconditional files are the real findings; each gets a T4 coverage trace under
  P2 when it can be run on its own.

## 4. Expected, written before looking

- Trixie image: the same 4 flagged files as zero2w, or a subset (zero2w had extra
  packages installed).
- Bookworm image: a similar small number, all runtime dispatch.
- Anything else is reported in full, whatever it is.

## 5. Order and limits

- Runs on the workstation, outside the board test order; it uses no board time
  and can run during T7 (it is single-threaded and reads local files only).
- Limits: Lite images only (no desktop packages); one build date per release;
  the static scan finds code that can run on an ARMv6 CPU, not code that does.
