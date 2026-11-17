# Decode test clips (protocol 1.4, test T3)

| File | Content | Size | SHA-256 | Reference MD5 of decoded frames |
|---|---|---|---|---|
| `clip-a.ivf` | AV1, 8-bit 4:2:0, 352x288, 30 frames | 890,656 B | `3ff4134d...0b220` | `aa658f6366f0017d59138bba2b39558b` |
| `clip-b.ivf` | AV1, 10-bit 4:2:0, 352x288, 30 frames | 928,171 B | `0dc5362a...a09a1` | `f823d16c265397f8afde6a89a50f8f1a` |

Full hashes: [SHA256SUMS](SHA256SUMS). Source pattern:
[`lab/tools/make-y4m.py`](../tools/make-y4m.py). Encoder and reference decoder:
`armv6study-encode:1.4` ([Dockerfile](../tools/Dockerfile.encode), Alpine 3.24.4,
`aom 3.14.1-r0`, `dav1d 1.5.3-r0`, x86_64). Encoder settings:

```
aomenc --passes=1 --cpu-used=4 --end-usage=q --cq-level=16 --threads=1 \
       --kf-max-dist=15 --limit=30 --ivf [--bit-depth=10 --input-bit-depth=10]
```

The reference MD5 is `dav1d -q -i <clip> --muxer md5 -o -`; x86_64 gives the same
value with and without `--cpumask 0`.
