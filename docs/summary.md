# Plain-language summary

**How many arm/v6 container images are quietly broken?** Michael Ugrin

This is a short, non-technical companion to the full report
([report.md](report.md)). It explains what I studied, what I
found, and why it matters, for readers who are not software engineers.

## The short version

Software for small, older Raspberry Pi computers is often packaged in a way
that cannot run on them. I checked 1,685 popular software packages labeled for
these computers and found that about a third contain code the computer cannot
run. Applying tests on the real hardware to the whole scan, I estimate that
one in eleven to one in four carries code that crashes the Pi Zero W when it
is loaded, though not always right at startup. Most of the packages that actually crash get their newer code from
two default settings. Go, a popular
programming language, builds for the newer chip unless told otherwise. And
QEMU, the simulator developers use to build and test these packages on
ordinary computers, pretends by default to be a newer chip, which lets newer
parts in. That same QEMU setting is why testing under QEMU catches neither
problem.
When I told the developers, 7 of 24 projects
changed their builds within about two days. Google also fixed a
related bug in libwebp, its widely used library for WebP images: on the
current Raspberry Pi OS, programs that use the system's copy crash on a Pi
Zero W when they open a WebP image. The fix has not reached Raspberry Pi OS
yet.

## The background, in plain terms

**Containers.** Much of today's software is shipped as a "container image": the
program plus everything it needs, packed into one bundle that runs the same way
anywhere. A single image is usually built several times, once for each kind of
computer chip, and each build carries a label saying which chip it is for.

**The chips.** Chips understand a fixed vocabulary of instructions. Newer chips
learn new words; older ones do not know them. The Raspberry Pi Zero, Zero W,
and the original Pi 1 use an older chip (its vocabulary is called ARMv6).
Most Raspberry Pis sold since then use newer chips (ARMv7 and later). An image
labeled for the older chip ("arm/v6") should only use the older words.

**What goes wrong.** If an arm/v6 image contains newer instructions, the older
chip hits a word it does not know. Usually the program is killed with an error
such as "Illegal instruction." In a tiny test program on the real chip, it did something
worse: it misread the instruction, carried on, and produced a wrong answer
without reporting any error.

**QEMU, at the center of it all.** Instead of building and testing on the
real, slow, older hardware, developers can use QEMU, a simulator that lets an
ordinary computer imitate a Raspberry Pi's chip. It is not a niche choice: it
is built into Docker. Docker Desktop uses it automatically, with no setup, and
Docker's documentation calls it "the easiest way to get started," while also
suggesting native machines or cross-compiling where possible
([Docker docs](https://docs.docker.com/build/building/multi-platform/)).
QEMU plays two roles, and its default setting, which imitates a *newer* chip,
undermines both:

- **When building**, some software that assembles a package (Python's
  installer, for example) asks "what chip am I on?" QEMU answers "a newer
  one," so the package gets parts made for the newer chip.
- **When testing**, QEMU runs those parts without complaint, because it is
  imitating a chip that understands them. The image passes, gets published,
  and only fails when someone runs it on the real device.

So the same tool that puts some of the wrong code in also hides all of it,
including the code that gets in another way (below). QEMU can be told
to imitate the older chip instead, which helps a lot, but as I found, even that
mode does not match the real chip exactly.

I found this in my own project first. I maintain ph-intercept, an
open-source dashboard for home network ad blockers such as Pi-hole. Its
release 1.5.4 contained code the Pi Zero cannot run, even though every
automated test had passed. I caught it by inspecting the image's contents,
not from a crash, and release 1.5.5 fixed it. Working out why led
to this study.

## What I asked

1. How many images labeled for the older chip contain newer code?
2. Does that code actually fail, in the simulator and on the real chip?
3. How does it get there?
4. Do these projects even say they support the older chip?

## How I did it

- **A large scan.** I collected 1,685 popular image versions from the three
  main public registries (most come from projects with over 100,000
  downloads) and wrote a tool
  that reads every program inside each image and checks which chip it was
  built for, without running anything.
- **Four ways of running the tests.** To compare what developers see with
  what really happens, I ran each test five times, on up to four platforms:
  every flagged image on the first two, and a selected set on the real
  boards:
  1. QEMU in its default mode (imitating a newer chip), the way it runs
     unless told otherwise;
  2. QEMU set to imitate the older chip, the better test a careful developer
     can run;
  3. a real Raspberry Pi Zero 2 W (a newer chip, as a comparison); and
  4. a real Raspberry Pi Zero W (the older chip, the "ground truth").
- **Predictions written first.** Before every test, I wrote down what I
  expected to happen and saved it with a timestamp. When a prediction turned
  out wrong, the result stays in the report with an explanation of why. A
  few analysis rules were set after seeing data; the notebook records them,
  along with every run, error, and correction.
- **Responsible disclosure.** Before naming broken images, I told their
  developers directly, in a public issue on their project, with the cause and
  a suggested fix. The first group had 30 days before publication; a second
  group, which I had missed at first, had about 24.

## What I found

- **About a third contain newer code.** 516 of 1,685 (31%) contain code for
  the newer chip, and 25 more are built for a different kind of chip
  altogether (26 in all, one of which also has newer code): 541 (32%) in all, and in 99 of them (6%) the problem is in the
  program that starts first. Even Docker's own curated
  "Official Images" are not immune: 5 of 41. Some of this code is safe,
  because well-written libraries check which chip they are on before using
  newer instructions.
- **Many really do crash.** Allowing for those safe cases, I estimate that
  one in eleven to one in four of the images carries code that crashes the
  real chip when it is loaded (two model scenarios, not a measured count). Not all of
  them crash at startup: of a random 30 such images tested on the Pi Zero W,
  half did. In QEMU set
  to the older chip, 138 of the 541 crashed at startup every time. Of 30 images
  that crashed in QEMU set to the older chip, 29 also crashed on the real Pi
  Zero W. A later, random check confirmed 22 more on the real hardware.
- **The scan's "clean" held up.** All 46 images marked clean that I could
  compare on the Pi Zero W started without a chip error. I tested startup
  only, and 46 tests cannot rule out a small share of misses (up to about
  8%). One more marked clean turned out
  to be built for a PC chip, which the scan did not catch. False alarms are
  more common: some flagged code is never run (see above).
- **The most common cause is a Go default.** The programming language Go
  builds for newer chips unless told otherwise, with no simulator involved.
  Of the 138 images that crashed in QEMU set to the older chip, 95 trace to
  this, and so do 21 of the 34 I confirmed on the Pi Zero W. The
  multi-platform example in Docker's own documentation does not set it, and
  9 of the projects I contacted build exactly that way.
- **The other main cause is ready-made Python packages for the newer chip**
  (33 of the 138). Python's installer picks them when the build machine says
  it has the newer chip, which is what QEMU's default setting says. (I did
  not check where each of these images was built.) I built the same simple
  package four ways. Built in QEMU imitating a newer chip, the installer
  downloaded a ready-made component for the newer chip, and the result
  crashed on the Pi Zero W. Built in QEMU set to the older chip, or on the Pi
  itself, it worked. Nothing else changed.
- **The bug also reaches the Pi's own operating system.** libwebp, Google's
  widely used library for WebP images, normally checks which chip it is on
  before using faster, newer instructions. When Debian, the Linux
  distribution Raspberry Pi OS is built from, switched to a different build
  method for it, the check was silently lost, because that build method did
  not turn it on. As a result, on the
  current Raspberry Pi OS (Trixie), a program using the system's own image
  library crashes when it opens a WebP image on a Pi Zero W: 10 times out of
  10 in my tests.
  The previous release (Bookworm) works. This affects programs on the Pi that
  use the system's library to open WebP images, not just containers.
- **Even QEMU's careful mode is imperfect.** Its "older chip" mode differs
  from the real chip in two ways: it rejects some code that the real chip
  runs (and runs wrongly), and it accepts some code that the real chip
  rejects. QEMU's developers have already fixed the second gap in their
  newest versions, but the copy that Docker's standard setup for GitHub's
  automated testing installs does not have that fix yet. Only the real hardware gives the true answer.
- **The label is usually not a promise.** Projects whose images crashed were
  *less* likely to say anywhere that they support the older Pis than projects
  whose flagged images did not crash (18% against 32%); compared with
  projects marked clean (27%), the difference was too small to be sure of. Many build from a list of chip types that many unrelated
  projects share word for word (39 of the 73 crashing projects whose build
  files I could see), which suggests the platform came with a
  standard list rather than being chosen for these Pis. Still, the
  label matters to real people: one project's issue tracker shows a user who
  asked for Pi Zero support, ran it happily, and a later user whose container would
  not start on a Pi Zero W; a long thread could not find out why.

## What has happened since (as of 2026-12-18)

- **Projects fixed their builds.** Of the first 34 confirmed broken images, I
  reported 29 to their developers (24 contacts); the other 5 no longer carried
  the older-chip label at their current version, or belong to an archived
  project. Within two days, 7 of the 24 projects
  acted: 5 fixed their build the way I suggested and 2 removed the
  older-chip label. Within fifteen days, five more fixed their builds, and one more
  nearly four weeks later. I tested eight of the fixed images on the Pi Zero W, and
  all eight now work. For five of the fixed projects, the fix is in their
  code but not yet confirmed in a released image, and I know of no release
  date; two of those five have test builds that work on the Pi Zero W. One of
  the two projects that removed the label has not yet published an image
  without it.
- **A second round.** While checking every claim in the report, I found that 22
  more images confirmed broken by a later test had never been reported. On
  2026-11-24 I reported the ones with an active project to report to (10
  images, 9 projects). Of the rest, 5 were covered by my earlier reports to
  the same developers, 4 had no public way to report, 2 are in projects that
  have been inactive for over a year, and 1 no longer uses the label. Within
  a week, 4 of those 9 projects fixed their build the way I suggested, a
  fifth did after 12 days, and the four rebuilt images I could test work on the Pi Zero W. One more fix waits for the project's next release, with no date I know of. Another owner
  asked for the fix as a pull request; I built and tested it on both Pis and
  sent it. One project showed that its main program never loads the broken
  file; only an internal testing tool does.
- **I corrected my own mistakes.** A developer's question showed that the fix I
  had suggested to certbot could not work, because its build uses a different
  installer. I then checked every fix I had posted against each project's
  build files: 4 of 39 were wrong. I corrected all four in public the same
  day.
- **Google fixed libwebp.** I reported the bug to the libwebp project,
  Raspberry Pi, and Debian. Less than two days later, a Google engineer fixed the
  library's build. I built the fixed version and confirmed on the Pi Zero W
  that it no longer crashes, while it still uses the faster instructions on
  the newer chip of the Pi Zero 2 W. The fix still has to travel: into a
  libwebp release, then into Debian, then into Raspberry Pi OS. Raspberry Pi
  has not replied; Debian's maintainer asked how urgent it is, and I
  answered.
- **Fixes at the source.** I proposed a change to BuildKit, the engine
  behind Docker's image builds, so that it asks QEMU for the right chip
  automatically. I built and tested that change: an image that used to
  crash now works on the Pi Zero W. If adopted, it would fix the QEMU cause for
  every project at once, rather than one by one. I also asked the project
  that packages QEMU for automated testing to ship QEMU's newer fix, and an
  outside contributor has proposed the fix I suggested to Docker's official
  documentation. The QEMU packager merged the update on 2026-12-18, though it
  is not yet in a release; the other two are still awaiting review.

## What developers can do

- Test arm/v6 images with QEMU set to the older chip, not its default, and
  remember that even this mode is not exact.
- For Go programs, tell the compiler which chip version to build for.
- For Python, build the packages that come with ready-made newer-chip parts
  from source for the older chip, or build on the device itself.
- Or drop the older-chip label if nobody tests it.
- For operating-system builders: a chip check is part of the build, and
  changing the build method can remove it without anyone noticing.

## What this study does not show

- It covers popular images from three registries at one point in time
  (November 2026), not every image ever published.
- It used one older-chip device. Other devices with the same chip should
  behave the same way, but I tested one.
- A passing test means the program started and loaded the suspect code; it
  does not prove every feature works.
- Download counts do not say how many people run these images on a Pi Zero,
  so I cannot say how many users were affected.
- I ran the images only with Docker. They use a standard format that Podman
  and Kubernetes also run, so the findings should carry over, but I did not
  test that, or build tools other than Docker's BuildKit.
- 25 of the 26 image versions built mainly, or at their starting program,
  for a different kind of chip altogether could not be tested in the simulator.
- I wrote the scanning tool, the test plans, and the predictions myself, and I
  maintain ph-intercept, the project whose bug started the study (its current
  image is in the sample and scans clean). Writing every prediction down
  before running it, and keeping the misses, are my safeguards against bias.

## How I worked

Most of the code, test runs, and drafts were produced with an AI assistant
(Claude, by Anthropic), under my direction. I set the questions, approved
every test plan and every message to a developer, and checked the results. The
report describes this in detail (section 2.6).

## Reading the full report

You do not need to read it all. A suggested path:

- **Abstract and section 1:** the problem and the four questions.
- **Section 3.3.1:** the four-way build experiment, the clearest single result.
- **Section 4:** what was reported and what changed.
- **Sections 5 and 6:** what developers should do, and the study's limits.

Sections 2 and 3.2 hold the method and statistics; they are there so others
can check and repeat the work.

## A few terms

- **Container image:** a packaged program with everything it needs to run.
- **Image version:** one labeled release of an image (the report calls it a
  tag). Counts in this summary are image versions.
- **arm/v6:** the label for builds meant for the older Raspberry Pi chip.
- **Simulator (QEMU):** software that imitates a chip on a different computer,
  used for testing.
- **Registry:** an online library of container images (Docker Hub, GitHub's,
  and Quay are the main public ones).
- **Upstream:** the original project that others build on; a fix upstream
  reaches everyone who uses it.
