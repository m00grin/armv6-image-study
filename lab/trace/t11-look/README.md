# T11 disagreements: looks on P2 (protocol 1.11 section 5, third bullet)

One extra run per image on P2 (workstation, `QEMU_CPU=arm1176`), same container
settings as T11 (`--rm --init --network none --dns 192.0.2.1 --dns-search .
--platform linux/arm/v6`) plus `QEMU_STRACE=1`, by arm/v6 manifest digest:

- 66 `bonukai/mediatracker@sha256:9263e05c6a1cb3c5e50f73c569cfaea4416614e588c5ee9b94b4c19eeb118c3f`,
  started 2026-11-18T11:49:46Z, exit 139.
- 64 `nriver/trilium-cn@sha256:9a4234c46dcb2de1e4d1f2d5472db09ed23b0be1d6354c3da53bf3363794a522`,
  started 2026-11-18T11:52:47Z, exit 139.

Files: `<n>-P2-strace.stderr.gz` (QEMU's syscall trace and the program's
stderr), `<n>-P2-strace.stdout`, `<n>-P2-strace.exit`, and
`<n>-frame_dummy.txt` (`.init_array` and the first constructor of
`/app/node_modules/better-sqlite3/build/Release/better_sqlite3.node`, read with
the pinned tools image `armv6study-disasm:1.3`). Neither image was on the
workstation before; both were removed after.

Image 16 (`netalertx-dev`) needed no run: its look reads the image's layers
(file capabilities, in the notebook) and the workstation's binfmt entry.

## Protocol 1.13.1, section 3b (T4 traces, `lab/tools/trace.py` unchanged)

- `P2-64-T1.json` and `.log.gz`: trilium-cn, its default command
  (`docker-entrypoint.sh /bin/sh -c "node /app/src/www"`), started
  2026-11-18T13:50:19Z, exit 139.
- `P2-66-T1.json` and `.log.gz`: mediatracker (`sh /docker/entrypoint.sh`),
  exit 1 before the addon is loaded: `trace.py` runs the container as the
  workstation user, and this entrypoint needs root (`chown ... Operation not
  permitted`, `su: must be suid to work properly`). No result for 66.
- `disasm/<n>-better_sqlite3-all.json`: `disasm.py --all` of each file.
- `--text-end`: the first LOAD segment's file size, 0x125c00 (64) and 0x11c644
  (66), from `readelf -l`.
