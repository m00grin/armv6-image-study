# Related work

This study sits where three areas meet: large-scale measurement of container
registries, Python's binary packaging rules, and the 32-bit ARM split between
ARMv6 and ARMv7. Each area has studied part of the problem. As far as I can find,
none has measured how often images labeled `linux/arm/v6` ship code an ARMv6 CPU
cannot run.

References are numbered and listed at the end. Every claim below was checked
against its source on 2026-11-17.

## 1. How I found the bug

I maintain ph-intercept, a self-hosted dashboard for Pi-hole, AdGuard Home, and
Technitium [1]. Release 1.5.4 (2026-11-07) shipped a `linux/arm/v6` image whose
MarkupSafe module was the ARMv7 build from a `musllinux_1_2_armv7l` wheel,
which a Raspberry Pi Zero, Zero W, or Pi 1 cannot run (on the Zero W, importing
it kills Python with SIGSEGV; control C1). I found it by inspecting the image's
compiled files, not from a crash. Release 1.5.5 fixed it by building MarkupSafe from source on arm/v6
(`PIP_NO_BINARY=markupsafe` when `TARGETVARIANT=v6`) [2], [3].

My CI never caught it, because the image was built and tested under QEMU, which
does not behave like an ARMv6 CPU by default (section 4). This study asks how many
other images have the same problem without anyone noticing.

## 2. Measurement studies of container registries

- **Shu, Gu, and Enck (2017)** built DIVA, a framework that finds, downloads, and
  analyzes Docker Hub images, and used it on 356,218 images to study known
  vulnerabilities [4]. Like this study, it reads what is inside images rather
  than trusting their labels.
- **Zhao et al. (2019)** analyzed over 167 TB of uncompressed Docker Hub images and
  found that only 3% of files are unique [5]. That redundancy is why my scanner
  caches results per layer digest.
- **Lin, Nadi, and Khazaei (2020)** built a dataset of 3,364,529 Docker Hub images
  and the 378,615 git repositories behind them, and studied base images,
  languages, tagging, and how images change over time [6].
- **Gkikopoulos, Schiavoni, and Spillner (2021)** is the closest prior work [7].
  They studied how Docker images depend on specific hardware (trusted execution,
  graphics acceleration, extension boards) and built a detector that warns about
  missing hardware before a container fails late. This study looks at a narrower
  and more basic dependency: the CPU instruction set itself.

None of these studies compares the contents of an image's platform variants with
the platforms they claim to support.

## 3. Python binary packaging

- **PEP 599, manylinux2014** [8], added the `armv7l` architecture to manylinux. It
  has no ARMv6 tag.
- **PEP 656, musllinux** [9], defines tags for Alpine-style systems. A
  musllinux wheel's architecture must match `sysconfig.get_platform()` on the host,
  which on Linux comes from the kernel's machine name (`uname -m`). On a real Pi
  Zero that name is `armv6l`, so pip will not install an `armv7l` wheel. Under
  QEMU's default CPU it is `armv7l`, so pip does. That one difference is the whole
  mechanism behind the bug.
- **pypi/warehouse issue 3668** (2018) [10] asks why PyPI accepts `linux_armv6l`
  and `linux_armv7l` wheels, which promise nothing about compatibility. In the
  discussion, a piwheels maintainer notes that pip reports `armv7` on a Pi 2 or 3
  even though Raspberry Pi OS uses ARMv6 userland: the same mismatch between what
  the machine reports and what the software needs.
- **piwheels** [11] builds wheels for Raspberry Pi OS on Pi 3 and 4 hardware and
  publishes most of them renamed as `armv6l`, with exceptions such as OpenCV and
  TensorFlow, which are built with optimisations available on Pi 3 and 4. Those
  exceptions are the same problem seen from the package side.
- **auditwheel** [12] checks which external shared libraries and versioned symbols
  a wheel uses. It does not check the CPU instruction set level, so it would pass
  every file this study flags.
- **PEP 817 (Draft) and PEP 825 (Provisional), wheel variants** [13], [14],
  propose wheels selected by hardware features, such as an x86-64 microarchitecture
  level. This is the general form of the problem: a platform tag says less than the
  code needs. ARMv6 versus ARMv7 is an older and narrower case of the same gap.

## 4. The ARMv6 and ARMv7 split in Linux distributions and containers

- **Debian `armhf` requires ARMv7.** Debian's hard-float port "requires at least an
  Armv7 CPU with Thumb-2 and VFP3D16" [15]. Debian's Raspberry Pi page explains
  that the Pi 1 and Zero CPU implements ARMv6 with VFP2, which is incompatible with
  that baseline, and that Raspberry Pi OS is built for ARMv6 with VFP2 for this
  reason [16].
- **Alpine `armhf` is ARMv6.** Alpine's `armhf` builds target ARMv6 with VFPv2,
  and its separate `armv7` builds match Debian's `armhf` [17].
- **QEMU reports `armv7l` by default.** QEMU user-mode emulation enables every CPU
  feature it can emulate unless told otherwise, so `uname -m` reports `armv7l`
  inside a `linux/arm/v6` build. Setting `QEMU_CPU=arm1176` makes it emulate the Pi
  Zero's CPU [18]. I confirmed both on my own workstation
  ([lab notebook](../lab/NOTEBOOK.md)).
- **Docker on a Pi Zero pulling the arm/v7 image.** moby/moby issue 37647 (2018)
  reports a Pi Zero pulling the v7 image from a multi-platform image it could not
  run [19]: the same confusion on the client side.
- **Arm build attributes.** The `.ARM.attributes` section that GCC and Clang write
  into ARM objects records the target architecture (`Tag_CPU_arch`, where 7 is
  Armv6KZ, as in the Arm1176, and 10 is Armv7), Thumb use, floating point, and
  NEON. Arm's ABI addenda define it [20], and it is what my scanner reads.

## 5. What is new here

1. A count, across popular images, of arm/v6 images that contain ARMv7 code.
2. Attribution of each bad file to where it came from (Python wheel, Node addon,
   the distribution, or the application), and for wheels, the exact wheel tag.
3. A separation of images that cannot start at all from images that fail only when
   a module is used, which is the harder case to notice.
4. Validation of the static findings on real ARMv6 and ARMv8 boards and under
   emulation.
5. A read-only scanner and a frozen dataset that anyone can rerun.

## References

[1] M. Ugrin, "ph-intercept," GitHub repository. [Online]. Available:
https://github.com/m00grin/ph-intercept (accessed Nov. 17, 2026).

[2] M. Ugrin, "ph-intercept changelog: 1.5.5," GitHub. [Online]. Available:
https://github.com/m00grin/ph-intercept/blob/main/CHANGELOG.md (accessed Nov. 17,
2026).

[3] M. Ugrin, "Install markupsafe from source on linux/arm/v6," commit aec7f44,
GitHub. [Online]. Available: https://github.com/m00grin/ph-intercept/commit/aec7f44
(accessed Nov. 17, 2026).

[4] R. Shu, X. Gu, and W. Enck, "A study of security vulnerabilities on Docker
Hub," in *Proc. 7th ACM Conf. Data and Application Security and Privacy
(CODASPY)*, 2017, pp. 269-280, doi: 10.1145/3029806.3029832.

[5] N. Zhao, V. Tarasov, H. Albahar, A. Anwar, L. Rupprecht, D. Skourtis, A.
Warke, M. Mohamed, and A. Butt, "Large-scale analysis of the Docker Hub dataset,"
in *Proc. 2019 IEEE Int. Conf. Cluster Computing (CLUSTER)*, 2019, pp. 1-10, doi:
10.1109/CLUSTER.2019.8891000.

[6] C. Lin, S. Nadi, and H. Khazaei, "A large-scale data set and an empirical study
of Docker images hosted on Docker Hub," in *Proc. 2020 IEEE Int. Conf. Software
Maintenance and Evolution (ICSME)*, 2020, pp. 371-381, doi:
10.1109/ICSME46990.2020.00043.

[7] P. Gkikopoulos, V. Schiavoni, and J. Spillner, "Analysis and improvement of
heterogeneous hardware support in Docker images," in *Distributed Applications and
Interoperable Systems (DAIS 2021)*, Lecture Notes in Computer Science, Springer,
2021, pp. 125-142, doi: 10.1007/978-3-030-78198-9_9. Preprint: arXiv:2105.02606.

[8] D. Ingram, "PEP 599: The manylinux2014 platform tag," Python Enhancement
Proposals, 2019. [Online]. Available: https://peps.python.org/pep-0599/ (accessed
Nov. 17, 2026).

[9] T. Chung, "PEP 656: Platform tag for Linux distributions using musl," Python
Enhancement Proposals, 2021. [Online]. Available: https://peps.python.org/pep-0656/
(accessed Nov. 17, 2026).

[10] "Why does warehouse allow linux_armv6l and linux_armv7l wheels?," pypi/warehouse
issue 3668, GitHub, 2018. [Online]. Available:
https://github.com/pypi/warehouse/issues/3668 (accessed Nov. 17, 2026).

[11] piwheels, "FAQ." [Online]. Available: https://www.piwheels.org/faq.html
(accessed Nov. 17, 2026).

[12] Python Packaging Authority, "auditwheel," GitHub repository. [Online].
Available: https://github.com/pypa/auditwheel (accessed Nov. 17, 2026).

[13] J. Dekhtiar et al., "PEP 817: Wheel variants: beyond platform tags," Python
Enhancement Proposals, 2025, Draft. [Online]. Available:
https://peps.python.org/pep-0817/ (accessed Nov. 17, 2026).

[14] J. Dekhtiar et al., "PEP 825: Wheel variants: package format," Python
Enhancement Proposals, 2026, Provisional. [Online]. Available:
https://peps.python.org/pep-0825/ (accessed Nov. 17, 2026).

[15] Debian Wiki, "ArmHardFloatPort." [Online]. Available:
https://wiki.debian.org/ArmHardFloatPort (accessed Nov. 17, 2026).

[16] Debian Wiki, "RaspberryPi." [Online]. Available:
https://wiki.debian.org/RaspberryPi (accessed Nov. 17, 2026).

[17] "ARM support in Linux distributions demystified," Eloy's website, Dec. 28,
2020. [Online]. Available: https://eloydegen.com/posts/arm-linux-distribtions/ (accessed
Nov. 17, 2026).

[18] "Docker buildx mulitarch armv6," Stack Overflow, question 66116587, 2021.
[Online]. Available: https://stackoverflow.com/questions/66116587 (accessed Nov.
17, 2026).

[19] "ARMv6 machine pulls v7 image from manifest list," moby/moby issue 37647,
GitHub, 2018. [Online]. Available: https://github.com/moby/moby/issues/37647
(accessed Nov. 17, 2026).

[20] Arm Ltd., "Addenda to, and errata in, the ABI for the Arm architecture," Arm
ABI documentation (abi-aa). [Online]. Available:
https://github.com/ARM-software/abi-aa/blob/main/addenda32/addenda32.rst (accessed
Nov. 17, 2026).
