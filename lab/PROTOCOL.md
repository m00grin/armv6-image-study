# Test protocol

**Version 1.22, 2026-11-24.** 1.0 (approved) plus: 1.1 set the T2 time limit
(section 5) and which ready-state checks apply to the workstation (section 4); 1.2
runs every container with `--init` (section 5), both before any run; 1.3 adopts the
disassembly and benchmark tools in
[proposals/tools-1.3.md](proposals/tools-1.3.md) (sections 7 and 8), approved
after runs P1 and P2 and during P3, which they do not affect; 1.4 adds test T3, a
libdav1d decode test (sections 5 and 6), and limits for workstation benchmarks
(section 8), from [proposals/decode-1.4.md](proposals/decode-1.4.md), approved
after P1 to P3 and before any T3 run or workstation benchmark; 1.5 adds clips C
to F to T3 and tests T4 (coverage trace), T5 (instruction probes), and T6 (build
experiment), from [proposals/decode-1.5.md](proposals/decode-1.5.md) and items C1
and C3 of [proposals/gaps-2026-11-17.md](proposals/gaps-2026-11-17.md), approved
before any of them ran; 1.6 allows up to 8 parallel containers on the workstation
for outcome-only tests (T4, T5, T7) and adds T7, an emulated startup sweep of
every flagged tier 1 image, from [proposals/parallel-1.6.md](proposals/parallel-1.6.md),
approved before any parallel or T7 run; 1.7 adds T8, a check of whether each
T7 repository intended to support ARMv6 hardware (public metadata only, no
contact with maintainers), from [proposals/intent-1.7.md](proposals/intent-1.7.md),
approved during T7 and before any T8 measurement; 1.8 adds T9, an offline scan
of the Raspberry Pi OS Bookworm and Trixie Lite images, from
[proposals/osimages-1.8.md](proposals/osimages-1.8.md), approved before either
image was downloaded; 1.9 adds T10, runs that test T9's libwebp prediction on
emulation and on the boards, from [proposals/webp-1.9.md](proposals/webp-1.9.md),
approved before any libwebp run; 1.10 gives every container `--dns 192.0.2.1
--dns-search .` (section 5) and records how T7's `running` outcomes are handled
(section 9), approved after T7 (approval in chat: "Yes, do it").; 1.11 adds T11, a validation set of
66 images drawn from T7 and run on P4 and serially on P2, from
[proposals/validation-1.11.md](proposals/validation-1.11.md), approved before any
P4 run.; 1.12 adds T12, blinded two-coder rating of how
explicitly each repository claims ARMv6 support, from
[proposals/claims-1.12.md](proposals/claims-1.12.md), approved before any
repository was read for it. Amendment 1.12.1 (same file) completes the sources
for GHCR images from GitHub's package-to-repository link, before any coding. Amendment
1.12.2 finds the source repository of Docker Hub images by fixed rules with
evidence, before coder A and with 3 of coder B's 40 coded. 1.13 fixes how T11
compares crash signals on real ARMv6 (a CPU fault is SIGILL, SIGTRAP, SIGBUS, or
SIGSEGV not seen on P1; the 1.11 SIGILL-only comparison is still reported), and
adds two checks before T11 on P4: the exit-status probes in `lab/probes-1.13/`
and a one-time fault-address diagnostic on P4, from
[proposals/signals-1.13.md](proposals/signals-1.13.md), approved after the first
P4 batch and before any T11 run on P4. 1.13.1 extends that diagnostic to P4
SIGILL images counted as T11 disagreements (images 64 and 66) and adds a T4
trace of the same file on P2, from
[proposals/faultdiag-1.13.1.md](proposals/faultdiag-1.13.1.md), approved after
the T11 analysis; T11's results are unchanged. 1.14 adds the probes to the
secondary CPUs' runs, two 16-bit Thumb probes (CBZ, IT) on every platform, and
a static check of the controls for ARMv6K-only instructions, with expected
outcomes from QEMU 8.2.2's source, from
[proposals/secondary-1.14.md](proposals/secondary-1.14.md), approved before any
secondary CPU run. 1.15 fixes how T6 (the build experiment from 1.5) is run:
one Dockerfile, four builds (B1 to B4), records, T2 on P1 to P4, and expected
outcomes, from [proposals/build-1.15.md](proposals/build-1.15.md), approved
before any build. 1.16 runs T10's Bookworm and Trixie environment images on
the Zero W as containers, from
[proposals/webp-bookworm-1.16.md](proposals/webp-bookworm-1.16.md), approved
before any such run. 1.17 extends T11's validation set with 30 flagged and 30
clean images drawn at random, so analysis plan section 5's corrected estimate
can be computed, from [proposals/correction-1.17.md](proposals/correction-1.17.md),
approved before the draw. 1.18 tests the QEMU claims behind the build-tool
reports (binfmt's QEMU and `QEMU_CPU`, the CBZ and IT fix, build B5), from
[proposals/emulation-1.18.md](proposals/emulation-1.18.md), and 1.19 builds
BuildKit with and without the proposed change and compares them (builds B6
and B7), from [proposals/buildkit-1.19.md](proposals/buildkit-1.19.md), and
1.20 builds libwebp's upstream CMake fix and the commit before it and runs
both on emulation and both boards (T13), from
[proposals/webpfix-1.20.md](proposals/webpfix-1.20.md), and 1.21 builds a
proposed fix for open-web-calendar and runs it on emulation and the Zero W
(T14), from [proposals/owcfix-1.21.md](proposals/owcfix-1.21.md), and 1.22
builds that fix with piwheels removed for arm/v6, arm/v7, and amd64 and runs it
on emulation and both boards (T14), from
[proposals/owcfix-1.22.md](proposals/owcfix-1.22.md), each approved before any
run.

This protocol checks the scanner's static verdicts by running the flagged code, on
real ARMv6 and ARMv8 boards and under emulation, and measures each run. Every run
records the protocol version it followed. Any change to this document after
approval gets a new version number, a note in the [lab notebook](NOTEBOOK.md), and
applies only to runs made after it.

## 1. Questions

1. Does code the scanner marks **incompatible** actually crash with SIGILL on an
   ARMv6 CPU, and run on an ARMv7 or newer CPU?
2. Does code marked **compatible** or **mixed** run on ARMv6?
3. Does QEMU with `QEMU_CPU=arm1176` crash in the same places as a real Pi Zero W?
4. Does QEMU's default CPU hide the problem, as CI does?

## 2. Platforms

| ID | Platform | CPU | Role |
|---|---|---|---|
| P1 | Workstation, QEMU default CPU (`max`) | emulated, all features | What CI sees |
| P2 | Workstation, `QEMU_CPU=arm1176` | emulated ARMv6KZ | Emulated Pi Zero |
| P3 | zero2w (Pi Zero 2 W, 32-bit OS) | Cortex-A53, ARMv8 | Positive control |
| P4 | zerow (Pi Zero W) | ARM1176JZF-S, ARMv6KZ | Ground truth |

Secondary emulated CPUs, run on the control set only after P1 to P4 are complete:
`arm1136-r2` (ARMv6K), `arm1136` (ARMv6), `arm11mpcore` (ARMv6K, multi-core), and
`cortex-a7` (ARMv7, positive control).

All platforms run the **same image bytes**: the `linux/arm/v6` manifest, pulled by
its digest with `--platform linux/arm/v6`. The Zero 2 W would otherwise pull the
arm/v7 image.

Machine state is fixed by the baselines in `lab/<machine>/` and frozen (no package
updates) for the whole test period. Workstation packages are on hold.

## 3. Control set (version 1)

Pinned to the digests the pilot scan read on 2026-11-16, so static and dynamic
results describe the same files.

| ID | Image | arm/v6 manifest digest | Static verdict | Files to test |
|---|---|---|---|---|
| C1 | `ghcr.io/m00grin/ph-intercept:1.5.4` | `sha256:fe58fb01...a781c1` | broken-on-use | `markupsafe/_speedups` (wheel `markupsafe-3.0.4`, armv7l) |
| C2 | `ghcr.io/m00grin/ph-intercept:1.5.5` | `sha256:ffb14a4e...826132` | clean | none flagged; MarkupSafe pure Python |
| C3 | `certbot/certbot:latest` | `sha256:f277d69d...c06d60` | broken-on-use | `uv`, `uvx` (wheel `uv-0.13.4`); `charset_normalizer/cd`, `md` (wheel `charset_normalizer-3.5.2`) |
| C4 | `nginx:alpine` | `sha256:4e57cc6f...f24f4` | flagged, suspected false positive | `/usr/lib/libdav1d.so.7.0.0` (Alpine package) |
| C5 | `alpine:latest` | `sha256:24744e24...b4e3` | clean | none; baseline that must always run |

Full digests are in the run configuration file and in `data/pilot-images.csv`.

## 4. Ready state

Before each batch on a machine, and recorded with the results:

1. Boot finished: `systemctl is-system-running` reports `running` (or `degraded`,
   with the failed units listed).
2. Docker active, no containers running, no leftover test images.
3. Not throttled now or since boot: `vcgencmd get_throttled` = `0x0`.
4. Idle: 1-minute load average below 0.5, and temperature recorded.
5. Snapshot saved: the full inventory, plus `uptime`, load, temperature, clocks,
   voltages, memory, and disk use.

If any check fails, the batch does not start, and the failure goes in the notebook.

On the workstation, checks 3 and the board readings in 5 (`vcgencmd`, throttling,
temperature) do not apply; it records load, memory, disk, and its own inventory.

## 5. Tests

Every container runs with `--init`, so the program under test is not PID 1. Linux
shields a container's PID 1 from signals it does not handle; in a pre-flight check,
a shell running as PID 1 that sent itself SIGILL did not die and hung under QEMU,
while the same shell under `--init` exited with code 132 as expected.

Each test runs **5 times** per platform. Any test whose 5 runs disagree is run
**10 more times** on that platform to find out why. Benchmarks (section 8) run
**10 times** each, since they measure time, where more samples help. Containers run with `--rm --network none`,
no volumes, and a time limit. From 1.10 also `--dns 192.0.2.1 --dns-search .`:
without them Docker copies the host's DNS server and search domain into the
container even with no network, and applications can print them. 192.0.2.1 is
reserved for documentation (RFC 5737). With no network this changes nothing an
application can do.

**T1, startup.** Run the image's default command, with no arguments or
configuration added, for at most 30 s; a container still running at 30 s is
stopped and recorded as `running`.
- "Normal" behaviour is not assumed per image. It is whatever the image does on P3,
  the ARMv8 positive control: for example, a service keeps running, and a tool
  like certbot prints usage and exits. Other platforms are compared with P3.

**T2, flagged files.** For each file in the "Files to test" column:
- Python extension module: `python3 -c "import <module>"`, where the module name
  comes from the file's path under `site-packages`, for example
  `import markupsafe._speedups`.
- Executable: run it with `--version`.
- Time limit for every T2 run: 120 s. A run that reaches it is stopped and
  recorded as `timeout`.
- Shared library with no Python in the image (C4): there is no meaningful way to
  run its code in isolation from C4 itself. It is recorded as **not executable** in
  T2 and tested by T3 instead.

**T3, decode (C4's libdav1d, from 1.4).** The test image `armv6study-decode:1.4` is
C4 plus Alpine's `dav1d 1.5.3-r0` program; the build checks that
`/usr/lib/libdav1d.so.7.0.0` stays byte-identical to C4's. It decodes two committed
AV1 clips (`lab/decode/`: A 8-bit, B 10-bit, 352x288, 30 frames) in two modes,
`auto` and `c-only` (`--cpumask 0`), 5 repeats each, 600 s limit per run. The MD5
of the decoded frames must match the x86_64 reference. Details:
[proposals/decode-1.4.md](proposals/decode-1.4.md). From 1.5, clips C to F
(film grain 8-bit and 10-bit, 4:4:4, 12-bit) are added under the same rules, with
`--filmgrain 1` for the grain clips; a clip whose x86_64 references with and
without assembly differ is dropped and logged.

**T4, coverage trace (workstation only, from 1.5).** One extra run of a T2 or T3
command under QEMU with `QEMU_LOG=in_asm,nochain,strace` written to a mounted
directory, container run as my user. The trace is matched against the
disassembly's ARMv7-only instruction addresses to count which of them ran. No
repeats: QEMU translation is deterministic for the same input; the trace is not a
pass or fail result, and it is not compared with timings.

**T5, instruction probes (from 1.5).** Tiny static programs in
`lab/probes/`, one per instruction kind, each running one instruction and exiting
0. Built once with the pinned assembler in `armv6study-disasm:1.3`, committed with
their SHA-256, and run from a `FROM scratch` image on every platform, 5 repeats,
30 s limit. Controls that must run on ARMv6 are included (VFPv2, ARMv6 media
instructions, `ldrex`/`strex`, Thumb-1). Outcomes as in section 6; the expected
result per platform is written down before the run.

**T6, build experiment (from 1.5).** The same minimal arm/v6 image
(`python:3.14-alpine` by digest, `pip install markupsafe==3.0.4`) built four ways:
default QEMU builder, builder with `QEMU_CPU=arm1176`, default builder with
`PIP_NO_BINARY=markupsafe`, and natively on the Zero W. For each: which file pip
installed (wheel tag or source build), the `.so` build attributes, and T2
(`import markupsafe._speedups`) on P2 and P4. Builds that pull from Docker Hub
wait until the tier 1 scan is done.

C2 and C5 have no flagged files. For them, T2 imports the same modules as their
broken counterparts (C2: `markupsafe`) to show the unflagged versions run.

## 6. Outcomes

Each run gets exactly one outcome:

| Outcome | Meaning |
|---|---|
| `crash-sigill` | Killed by SIGILL (exit code 132 from Docker, or signal 4) |
| `crash-other` | Killed by another signal, recorded |
| `error` | Exited non-zero without a signal, for example a Python ImportError |
| `ok` | Did what the test asks (T2, T3 with the reference MD5), or exited the same way as on P3 (T1) |
| `ok-wrong-output` | T3 only: exited 0 but the MD5 differs from the reference |
| `running` | Still running at the T1 time limit, then stopped |
| `timeout` | Hit the time limit (T2) |
| `infra` | The test could not run (pull failure, Docker error); not counted as a result |

An `ok` on a file marked incompatible means "not triggered on this code path", not
"compatible". Importing a module runs only its initialisation code.

A platform's result for a test is the outcome all 5 runs agree on. If runs
disagree, the result is `inconsistent`, and every run is reported.

## 7. Disassembly check

For every flagged file, disassemble it on the workstation and record whether it
contains instructions that ARMv6KZ lacks (for example `movw`, `movt`, `dmb`,
`ubfx`, `sdiv`, NEON). The disassembler runs in a container pinned by digest;
nothing is installed on the workstation or the boards. The tool and its image are
chosen and recorded before use.

## 8. Measurements

Per run:
- wall time from `docker run` to exit or stop
- exit code, signal, full stdout and stderr
- kernel log lines from the run window, where the machine allows reading them
  (checked before the first batch; recorded as unavailable otherwise)

Per image, per machine:
- pull time, bytes transferred, and image size on disk

Per batch, before and after (boards):
- temperature, ARM and core clocks, core voltage, `get_throttled` (current and
  since-boot bits), memory, swap, disk use, load average

Per batch (workstation):
- QEMU CPU model, host load before and after, wall time compared with the same test
  on real hardware

Once per machine per protocol version, after the control tests:
- **Storage:** sequential and random read and write speed of the boot card.
- **CPU:** a short, fixed workload for comparing raw speed across boards and
  emulation.

Benchmark tools and settings: [proposals/tools-1.3.md](proposals/tools-1.3.md)
(1.3). On the workstation (1.4), each benchmark container is capped at 2 GiB of
memory and 512 processes, and a batch starts only with 8 GiB or more available,
1-minute load at most 2, and the tier 1 scan finished.

## 9. Order and isolation

- One machine under test at a time. From 1.6, outcome-only tests on the
  workstation (T4, T5, T7) may run up to 8 containers at once; their wall times
  are marked parallel and never compared. Timed tests and boards stay serial.
- **T7 `running` outcomes (1.10).** proposals/parallel-1.6.md says every T7
  timeout is rerun serially. After T7, the records showed this would not change
  any result: the calibration control C1 took 10.07 s on P2 next to 9 to 10
  other containers against 9.96 s alone (about 1% slower), and of 700 SIGILL
  runs the slowest came at 40.3 s, none at or above 45 s. A serial rerun could
  only catch a crash in roughly the last 0.6 s before the 60 s limit. So
  `running` outcomes are logged as they are, not rerun, except images whose own
  runs end close to the limit (any outcome at or above 45 s that differs from
  `running` among their runs): those are rerun serially, 5 runs per platform.
  Images whose P1 and P2 outcomes differ without SIGILL go to the board
  validation set (gap review D2).
- Order per machine: ready state, pull C1 to C5, T1 then T2 for each image, after
  snapshot, remove test images, final snapshot.
- Platform order: P1, P2, P3, then P4 once the Zero W is set up, then the secondary
  CPUs.
- **Stop rules:** stop the batch and log why if a board reports throttling or
  under-voltage, temperature passes 70 °C, or 3 `infra` outcomes occur in a row.

## 10. Data

```
lab/runs/<run-id>/
  config.json        protocol version, platform, image digests, tool versions
  before.txt         ready-state snapshot
  after.txt          end-of-batch snapshot
  runs.jsonl         one line per run: test, image, file, repeat, outcome,
                     exit code, signal, wall time, start time (UTC)
  output/            full stdout and stderr per run
```

Run IDs are `<UTC date>-<platform>-<n>`. Everything under `lab/runs/` goes through
the privacy check before it is committed.

## 11. Analysis

For every flagged and control file: the static verdict, then the P1, P2, P3, and P4
outcomes. The expected pattern for an incompatible file is `ok` on P1 and P3 and
`crash-sigill` on P2 and P4. Every departure from that pattern is reported and
explained, not dropped.
