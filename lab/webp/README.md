# T10 test files (protocol 1.9)

Made once with [`encode.py`](encode.py) in E-bookworm (the Raspberry Pi OS Lite
Bookworm 2026-10-06 root file system from T9, imported as an arm/v6 image) under
P1, libwebp encoder 1.2.4. Committed before any decode run.

| File | Kind | Size (bytes) | SHA-256 |
|---|---|---|---|
| `files/w1-lossy.webp` | VP8, quality 75 | 31,258 | `aebfbaf7...edcb601e` |
| `files/w2-lossless.webp` | VP8L | 107,160 | `ac0e6ba3...b158463a34` |

Source pixels: 256 × 256 RGBA, MD5 `48f17888c0211072b3abfad4ba27f1f7`.
Full hashes in [`files/SHA256SUMS`](files/SHA256SUMS), the encoder record in
[`files/encode-record.json`](files/encode-record.json).

Base images (`docker import --platform linux/arm/v6` of T9's copies, owner and
group set to 0): `armv6study-webp-base-bookworm:1.9` `sha256:3172bfee527e...`,
`armv6study-webp-base-trixie:1.9` `sha256:4927def56b00...`.
