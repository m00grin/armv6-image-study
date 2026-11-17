# T7 run 2026-11-17-sweep-1 (protocol 1.6)

- `config.json`, `runs.jsonl` (5,962 runs), `pulls.jsonl` (779 pull attempts).
- `output.tar.gz`: each run's stdout and stderr (last 20,000 characters), as
  `output/<output_tag>.out` and `.err`, packed into one archive after the run.
- **Redaction:** Docker copies the host's DNS setting into containers even with
  `--network none`. Some applications printed it (failed lookups, a generated
  `resolver` line). In 94 output files the address was replaced with
  `<host-dns>` before packing. Nothing else was changed.
