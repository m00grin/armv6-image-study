# Related work

This study sits where three areas meet: large-scale measurement of container
registries, Python's binary packaging rules, and the ARM 32-bit ABI split between
ARMv6 and ARMv7. Each area has studied part of the problem. As far as we can find,
none has measured how often images labeled `linux/arm/v6` ship code an ARMv6 CPU
cannot run.

## 1. How the bug was found

The study starts from a real bug in ph-intercept, a self-hosted dashboard for
Pi-hole, AdGuard Home, and Technitium. Release 1.5.4 (2026-11-07) shipped a
`linux/arm/v6` image whose MarkupSafe module was the ARMv7 build from the
`musllinux_1_2_armv7l` wheel. On a Raspberry Pi Zero, Zero W, or Pi 1 that module
dies with "Illegal instruction". Release 1.5.5, the same day, fixed it by building
MarkupSafe from source on arm/v6 (`PIP_NO_BINARY=markupsafe` when
`TARGETVARIANT=v6`). See the [1.5.5 changelog entry][phi-changelog] and the
[fix commit][phi-fix].

No CI system caught it, because the image was built and tested under QEMU, which
does not behave like an ARMv6 CPU (section 4). The question this study asks is how
many other images have the same problem and nobody has noticed.

## 2. Measurement studies of container registries

- **Shu, Gu, and Enck (2017).** "A Study of Security Vulnerabilities on Docker Hub."
  CODASPY 2017. One of the first large scans of Docker Hub image contents, looking
  for known-vulnerable packages. Like this study, it reads image contents rather
  than trusting the labels.
- **Zhao et al. (2019).** "Large-Scale Analysis of the Docker Hub Dataset." IEEE
  CLUSTER 2019. Downloaded about 47 TB of compressed layers and studied files and
  deduplication. It found that only about 3% of files are unique, which is why this
  study caches results per layer digest. It covered only the `latest` tag, and
  architecture variants were not its focus.
  [IBM Research][zhao2019]
- **Lin, Nadi, and Khazaei (2020).** "A Large-scale Data Set and an Empirical Study
  of Docker Images Hosted on Docker Hub." ICSME 2020, pp. 371 to 381. A dataset of
  3.36 million images linked to their source repositories, with trends in base
  images and languages. It did not look at per-platform contents.
  [PDF][lin2020], [Zenodo artifact][lin2020-zenodo]
- **Gkikopoulos, Schiavoni, and Spillner (2021).** "Analysis and Improvement of
  Heterogeneous Hardware Support in Docker Images." DAIS 2021, arXiv:2105.02606.
  The closest prior work. It studies images that depend on special hardware
  (GPUs, trusted execution, extension boards) and proposes a detector that warns
  before a container fails late. This study does the same for one specific,
  silent failure: the CPU instruction set itself. [arXiv][gkikopoulos2021]

## 3. Python binary packaging

- **PEP 599, manylinux2014.** Defines the `manylinux2014_armv7l` tag, which assumes
  CentOS 7 altarch armv7 (ARMv7, hard float). There is no manylinux tag for ARMv6.
  [PEP 599][pep599]
- **PEP 656, musllinux.** Defines `musllinux_X_Y_<arch>` tags for Alpine-style
  systems, again with `armv7l` and no `armv6l` variant in common use.
  [PEP 656][pep656]
- **pip and `packaging` pick tags from `uname -m`.** On a real Pi Zero the machine
  is `armv6l`, so pip refuses `armv7l` wheels and builds from source. Inside a QEMU
  build the machine is `armv7l`, so pip installs them. This single difference is
  the whole bug.
- **pypa/warehouse#3668.** Discussion of PyPI accepting `linux_armv6l` and
  `linux_armv7l` wheels, and the view that a wheel built for a narrower CPU than its
  tag says is a packaging bug. [Issue][warehouse3668]
- **piwheels.** Builds wheels for Raspberry Pi OS on Pi 2/3/4 hardware and retags
  most of them as `armv6l`, except optimized packages such as OpenCV and
  TensorFlow, where it warns the wheel may not run on a Pi Zero. That exception is
  the same failure this study measures, seen from the package side.
  [piwheels FAQ][piwheels]
- **auditwheel.** Checks that a manylinux or musllinux wheel only links against
  allowed system libraries. It does not check instruction set level, so it would
  pass every flagged file in this study. [auditwheel][auditwheel]
- **PEP 817 and PEP 825, wheel variants (drafts, 2026).** Propose wheels selected by
  CPU features, for example `x86_64` level v3 (AVX2). This is the general form of
  the problem: a platform tag says less than the code needs. ARMv6 vs ARMv7 is an
  older, smaller case of the same gap. [PEP 825][pep825], [PEP 817][pep817]

## 4. The ARMv6 / ARMv7 split in Linux distributions and containers

- **Debian `armhf` requires ARMv7.** Debian's hard-float port targets ARMv7 with
  Thumb-2 and VFPv3-D16, so Pi 1 and Pi Zero CPUs cannot run it. Raspbian (now
  Raspberry Pi OS 32-bit) rebuilt Debian for ARMv6 with VFPv2 for this reason.
  [Debian ArmHardFloatPort][debian-armhf], [Debian RaspberryPi][debian-rpi]
- **Alpine `armhf` is ARMv6.** Alpine's `armhf` architecture targets ARMv6 with
  VFPv2, and a separate `armv7` architecture matches Debian's `armhf`. Docker's
  official `arm32v6` images are mostly Alpine-based for this reason.
  [ARM support in Linux distributions][degen2020]
- **QEMU reports `armv7l` by default.** QEMU user-mode emulation uses its most
  capable CPU model unless told otherwise, so `uname -m` prints `armv7l` inside a
  `linux/arm/v6` build. Setting `QEMU_CPU=arm1176` makes it report `armv6l`.
  [Stack Overflow 66116587][so66116587]
- **Docker on Raspberry Pi OS pulling arm/v7 images.** moby/moby#37647 reports
  Docker on ARMv6 boards selecting arm/v7 images, the client side of the same
  confusion. [Issue][moby37647]
- **Arm build attributes.** The `.ARM.attributes` section that every GCC or Clang
  ARM object carries records the target architecture (`Tag_CPU_arch`), Thumb use,
  floating point, and NEON. It is defined in the Arm ABI addenda (IHI 0045) and is
  what this study's scanner reads. [Arm ABI addenda][arm-addenda]

## 5. What is new here

1. A count, across popular images, of arm/v6 images that contain ARMv7 code.
2. Attribution of each bad file to where it came from (Python wheel, Node addon,
   the distro, or the app), and for wheels, the exact wheel tag.
3. A separation of images that cannot start at all from images that fail only when
   a module is used, which is the harder case to notice.
4. A read-only scanner and frozen dataset anyone can rerun.

[phi-changelog]: https://github.com/m00grin/ph-intercept/blob/main/CHANGELOG.md
[phi-fix]: https://github.com/m00grin/ph-intercept/commit/aec7f44
[zhao2019]: https://researcher.ibm.com/publications/large-scale-analysis-of-docker-images-and-performance-implications-for-container-storage-systems
[lin2020]: https://pacs.eecs.yorku.ca/pubs/pdf/lin2020docker.pdf
[lin2020-zenodo]: https://zenodo.org/record/3862987
[gkikopoulos2021]: https://arxiv.org/abs/2105.02606
[pep599]: https://peps.python.org/pep-0599/
[pep656]: https://peps.python.org/pep-0656/
[warehouse3668]: https://github.com/pypa/warehouse/issues/3668
[piwheels]: https://piwheels.org/faq.html
[auditwheel]: https://github.com/pypa/auditwheel
[pep825]: https://peps.python.org/pep-0825/
[pep817]: https://peps.python.org/pep-0817/
[debian-armhf]: https://wiki.debian.org/ArmHardFloatPort
[debian-rpi]: https://wiki.debian.org/RaspberryPi
[degen2020]: https://eloydegen.com/posts/arm-linux-distribtions
[so66116587]: https://stackoverflow.com/questions/66116587/docker-buildx-mulitarch-armv6
[moby37647]: https://github.com/moby/moby/issues/37647
[arm-addenda]: https://github.com/ARM-software/abi-aa/blob/main/addenda32/addenda32.rst
