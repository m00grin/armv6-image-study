# T12 coding instructions (protocol 1.12)

Same instructions for both coders. Read only the two sources given for each
repository: its Docker Hub description and its GitHub README. Nothing else: no
other pages, no image tags, no earlier results of this study.

For each repository, give the strongest claim its sources make about running on
ARMv6:

| Level | Name | The documentation... |
|---|---|---|
| 3 | hardware claim | names an ARMv6 board or CPU as supported: Raspberry Pi Zero or Zero W, Pi 1 (A, B, A+, B+), Compute Module 1, ARM11 or ARM1176, BCM2835; or says it runs on "all" or "any" Raspberry Pi models |
| 2 | platform claim | names arm/v6 as a supported or built platform: `linux/arm/v6`, `arm/v6`, `armv6`, `armv6l`, `arm32v6`, or a table or list of platforms that includes it |
| 1 | vague | mentions Raspberry Pi without a model, or 32-bit ARM in general (`arm`, `arm32`, `armhf`, "ARM devices") |
| 0 | none | none of the above |

Flags, next to the level:
- **disclaims** (yes/no): says ARMv6 or a Pi Zero is not supported, untested,
  or known to fail. A disclaimer is not a claim.
- **unreadable** (yes/no): neither source is available: the image links no source
  repository and its Docker Hub description is empty or missing. This means no
  linked source, not that the project has no documentation anywhere. Do not code
  from pages found outside the two sources.

Where it is unclear, choose the lower level, and say why in one line.

Notes:
- The Raspberry Pi Zero 2 W is ARMv7/ARMv8, not ARMv6: "Zero 2" alone is level 1.
- "armhf" alone is level 1, even though some distributions build armhf for ARMv6.
- A claim counts wherever it appears in the two sources, including badges,
  platform tables, and example commands (`--platform linux/arm/v6`).
- On Docker Hub, only the Overview (the repository's description) is a source.
  The Tags tab is not: it lists platforms per tag, often hides `latest` among
  many newer tags, and says nothing the publisher wrote.

Output, one line per repository, CSV with a header:

```
id,level,disclaims,unreadable,where,reason
R001,2,no,no,readme,"platform table lists linux/arm/v6"
```

`where` is `hub`, `readme`, `both`, or `none`. `reason` is one short line in your
own words, not a quote of more than a few words.
