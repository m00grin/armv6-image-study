# Zero W day (P4): runbook and predictions

Written 2026-11-17, before the Zero W was set up. Every prediction below was
committed before this file, in the place linked; this file only collects them in
run order. Nothing here changes the protocol.

## 1. Setup (HARDWARE-SETUP.md)

1. Flash Raspberry Pi OS Lite (32-bit) Trixie 2026-10-06 with Imager 2.0.12
   (1.8.5 failed on Trixie's first-boot format, NOTEBOOK 00:15).
2. First boot, SSH, `sudo apt-get install -y docker.io`, then the same
   `apt update && apt upgrade` as zero2w, so both boards match; record versions.
3. Add `zerow=` to `~/.config/armv6-image-study/boards.env` (private).
4. Baseline with `lab/inventory.sh`; freeze the board. Record the power setup
   (charger model, cable) without serial numbers; read `get_throttled` under load.
5. Compare `libcrypto.so.3` and `libwebp.so.7` hashes with T9's Trixie image and
   with zero2w (`9d61984c...` for libcrypto).

## 2. Runs, in order (each through `lab/harness/batch.py`)

| Step | What | Prediction | Where it was written |
|---|---|---|---|
| P4:controls | T1 and T2 on C1 to C5 | same as P2: C1 T1 and T2 SIGILL; C3 T1 and all four C3 T2 SIGILL; C2, C4, C5 as P1 | PROTOCOL section 11 (expected pattern), NOTEBOOK P2 table |
| P4:decode | T3, 6 clips x 2 modes | all `ok`, MD5 equal to the reference (no NEON, so C code and non-NEON assembly) | proposals/decode-1.4.md and 1.5.md |
| P4:probes | T5, 18 probes | lab/probes/EXPECTED.md, P4 column | that file (committed 07:53:47) |
| P4:webp | T10, W1 and W2 natively | **SIGILL for both, 5 of 5** | proposals/webp-1.9.md section 5 |
| P3:webp | T10 on zero2w | `ok` for both | same |
| P4:bench | benchmarks | measurement only, no prediction | proposals/tools-1.3.md |
| SSH login | every SSH session runs `sshd-session`, which links `libcrypto.so.3` | logins work (OpenSSL dispatch) | NOTEBOOK, A8 scan |
| T11 | validation set, if 1.11 is approved | P4 equals P2 per image | proposals/validation-1.11.md |
| T6 | native build of `markupsafe==3.0.4` | protocol 1.5 | proposals/decode-1.5.md (C3) |

## 3. Stop rules (PROTOCOL section 9)

Throttling or under-voltage, temperature over 70 °C, or 3 `infra` outcomes in a
row: stop, log, and look before going on. The Zero W runs bare (no case).
