# Guides for writing up the study

Checked 2026-11-17 against the sources themselves. The report follows these, and
before publishing every essential item below gets a pointer to where the report
or the repository meets it, or a stated reason why it does not apply.

## 1. Empirical Standards (ACM SIGSOFT)

The ACM SIGSOFT Empirical Standards [1] are short, public checklists of what
reviewers expect from a given kind of study (checked at commit 9da190db of
github.com/acmsigsoft/EmpiricalStandards, 2026-11-06). Three apply:

- **General Standard** (every study). Essential items include: research question
  and motivation; methodology named and appropriate; what, where, when, and how
  data were collected; how data were analyzed; results that answer the
  questions; assumptions of statistical tests; implications; all major
  limitations; conclusions linked to evidence; risks and harms of the research
  addressed; visualizations not misleading.
- **Repository Mining** (the registry scan is mining public repositories of
  container images). Essential items include: why mining fits the problem; units
  of analysis; data sources and why; how repositories were selected and how the
  selection was validated; the selected repositories; acquisition procedure;
  sampling strategy when not everything is processed; dataset characteristics;
  preprocessing; measures and their validity; threats to external validity.
- **Benchmarking** (the board and emulation benchmarks, which are context, not
  findings). Essential items include: setup and workload described well enough to
  replicate; enough repetitions to judge stability; construct validity.

## 2. Studies of container image ecosystems

The report's structure (sample and data set, findings per question, threats to
validity) follows published studies of the same kind of data, already in the
related work and verified there:

- R. Shu, X. Gu, and W. Enck, "A study of security vulnerabilities on Docker
  Hub," CODASPY 2017, doi: 10.1145/3029806.3029832.
- N. Zhao et al., "Large-scale analysis of the Docker Hub dataset," IEEE CLUSTER
  2019, doi: 10.1109/CLUSTER.2019.8891000.
- C. Lin, S. Nadi, and H. Khazaei, "A large-scale data set and an empirical study
  of Docker images hosted on Docker Hub," ICSME 2020, doi:
  10.1109/ICSME46990.2020.00043.

Each will be read for how it reports its sample, its tooling, and its threats to
validity before the report is drafted; the related work already checks their
claims.

Read 2026-11-19 for the second draft (Zhao et al. and Lin et al. in full from
author copies; Shu et al. only through its abstract and a secondary summary,
since the full text is paywalled, so nothing below rests on it):

- Data collection is given step by step, with the date of each step, the count
  after it, and what failed and why (Zhao: images not downloaded, 13% needed
  authentication, 87% had no `latest` tag). The report's section 2.1 does the
  same.
- A short dataset-characterization section comes before the findings (Zhao
  section IV; Lin section IV). Report section 2.2.
- Results are organized by research question (Lin section V). Report section 3.
- Threats are split into construct, internal, and external validity (Lin
  section VII); implications are addressed to each audience (Lin section VI).
  Report sections 5 and 6.

## 3. AI use

See [ai-use.md](ai-use.md): COPE (methods section), ACM (methods section, in
detail, for AI used in the research itself), IEEE (acknowledgments).

## 4. Reference style

IEEE, numbered, with DOIs where they exist and access dates for web sources, as
in the related work.

## References

[1] P. Ralph et al., "Empirical standards for software engineering research,"
arXiv:2010.03525 [cs.SE], 2021. (Citation form as the project asks, in its
HowToCite.md.)
