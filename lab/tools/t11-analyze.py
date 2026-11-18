#!/usr/bin/env python3
"""T11 analysis, protocol 1.13 section 3 (amending proposals/validation-1.11.md section 5).

    python3 -E -s lab/tools/t11-analyze.py > lab/validation/t11-analysis.md

Inputs: the T11 list (lab/validation/t11-list.json), the P2 runs
2026-11-17-t11-P2-{1,2,3}, the P4 run 2026-11-18-t11-P4-1, T7's P1 runs
(2026-11-17-sweep-1), and the enriched scan records (results/tier1-enriched/)
for the exploratory Thumb-2 split.

Classes (1.13 section 3), per image:
  P2 CPU fault: one test (T1 or T2) ended in SIGILL in all 5 runs, and T7's P1
    runs of the image had no SIGILL.
  P4 CPU fault: one test ended in SIGILL, SIGTRAP, SIGBUS, or SIGSEGV in all 5
    runs, and T7's P1 runs of the image did not end in that signal. (T7 ran T1
    only on P1; for a T2 signal the check is against T7's T1 runs, stated in the
    output.) No image had mixed outcomes within a test, so "all 5" and "any"
    give the same classes here; the tool reports any mix it finds.
  Other signals (SIGABRT, SIGKILL, ...): listed apart.
Images in the 2x2 ("a CPU outcome on both"): run on both platforms, no test
pull failure, not G5 (1.11 section 4: not testable on P2), and no infra outcome
(exit 125 to 127) on either side unless the other side has a CPU fault (so an
image that faults on one platform and cannot start on the other stays in, as a
disagreement). Every excluded image is listed with its reason.
"""

import collections
import glob
import json
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
LAB = os.path.dirname(HERE)
ROOT = os.path.dirname(LAB)
P2_RUNS = [f"2026-11-17-t11-P2-{i}" for i in (1, 2, 3)]
P4_RUNS = ["2026-11-18-t11-P4-1"]
CPU_P4 = {4, 5, 7, 11}
SIG = {4: "SIGILL", 5: "SIGTRAP", 6: "SIGABRT", 7: "SIGBUS", 9: "SIGKILL", 11: "SIGSEGV"}


def load(runs):
    d = collections.defaultdict(lambda: collections.defaultdict(list))
    for run in runs:
        for ln in open(os.path.join(LAB, "runs", run, "runs.jsonl")):
            r = json.loads(ln)
            d[r["ref"]][r["test"]].append(r)
    return d


def label(r):
    if r["stopped_at_limit"]:
        return "running"
    if r["signal"]:
        return SIG.get(r["signal"], f"signal {r['signal']}")
    if r["exit_code"] in (125, 126, 127):
        return f"infra {r['exit_code']}"
    return f"exit {r['exit_code']}"


def test_summary(recs):
    c = collections.Counter(label(r) for r in recs)
    return ", ".join(f"{k} {v}/{len(recs)}" if len(c) > 1 else f"{k} x{v}" for k, v in sorted(c.items()))


def wilson(k, n, z=1.959964):
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    den = 1 + z * z / n
    mid = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (mid - half, mid + half)


def kappa(a, b, c, d):
    n = a + b + c + d
    po = (a + d) / n
    pe = ((a + b) * (a + c) + (c + d) * (b + d)) / (n * n)
    return (po - pe) / (1 - pe) if pe < 1 else float("nan")


def table(title, rows, cols, cell):
    out = [f"**{title}**", "", "| | " + " | ".join(cols) + " | total |", "|---|" + "---|" * (len(cols) + 1)]
    for r in rows:
        vals = [cell(r, c) for c in cols]
        out.append(f"| {r} | " + " | ".join(str(v) for v in vals) + f" | {sum(vals)} |")
    tot = [sum(cell(r, c) for r in rows) for c in cols]
    out.append("| total | " + " | ".join(str(v) for v in tot) + f" | {sum(tot)} |")
    return out


def two_by_two(name, items, fa, fb, la="P2", lb="P4"):
    n = collections.Counter((fa(i), fb(i)) for i in items)
    a, b, c, d = n[(True, True)], n[(True, False)], n[(False, True)], n[(False, False)]
    N = a + b + c + d
    out = table(name, [f"{la} yes", f"{la} no"], [f"{lb} yes", f"{lb} no"],
                lambda r, col: n[(r.endswith("yes"), col.endswith("yes"))])
    lo, hi = wilson(a + d, N)
    out += ["", f"Agreement {a + d}/{N} = {100 * (a + d) / N:.1f}% (95% Wilson {100 * lo:.1f} to {100 * hi:.1f}); "
            f"Cohen's kappa {kappa(a, b, c, d):.3f}.", ""]
    return out


def main():
    rows = json.load(open(os.path.join(LAB, "validation", "t11-list.json")))["images"]
    p2, p4 = load(P2_RUNS), load(P4_RUNS)
    p1sig = collections.defaultdict(set)
    for ln in open(os.path.join(LAB, "runs", "2026-11-17-sweep-1", "runs.jsonl")):
        r = json.loads(ln)
        if r["platform"] == "P1":
            p1sig[r["ref"]].add(r["signal"])
    enr = {}
    for p in glob.glob(os.path.join(ROOT, "results", "tier1-enriched", "*.json")):
        d = json.load(open(p))
        enr[d["ref"]] = d

    items, mixed = [], []
    for i, row in enumerate(rows, 1):
        ref = row["ref"]
        it = {"n": i, "group": row["group"], "name": ref.split("@")[0], "ref": ref, "p2": p2.get(ref, {}),
              "p4": p4.get(ref, {}), "p1sig": p1sig[ref]}
        for plat in ("p2", "p4"):
            for t, recs in it[plat].items():
                if len({label(r) for r in recs}) > 1:
                    mixed.append((i, plat, t))
        sig2 = {t: {r["signal"] for r in recs} for t, recs in it["p2"].items()}
        sig4 = {t: {r["signal"] for r in recs} for t, recs in it["p4"].items()}
        it["p2_fault"] = any(s == {4} for s in sig2.values()) and 4 not in it["p1sig"]
        it["p4_fault_sigs"] = sorted({next(iter(s)) for s in sig4.values()
                                      if len(s) == 1 and next(iter(s)) in CPU_P4 and next(iter(s)) not in it["p1sig"]})
        it["p4_fault"] = bool(it["p4_fault_sigs"])
        it["p2_sigill"] = it["p2_fault"]
        it["p4_sigill"] = any(s == {4} for s in sig4.values()) and 4 not in it["p1sig"]
        it["other_sig"] = sorted({r["signal"] for recs in list(it["p2"].values()) + list(it["p4"].values())
                                  for r in recs if r["signal"] and r["signal"] not in CPU_P4})
        bad = [f for f in enr.get(ref, {}).get("files", []) if f.get("verdict") == "incompatible"]
        it["thumb2"] = any("Thumb-2" in f.get("reasons", []) for f in bad)
        why = None
        if row["group"] == "G5":
            why = "G5, not testable on P2 (1.11 section 4)"
        elif not it["p4"]:
            why = "not pulled on P4"
        elif not it["p2"]:
            why = "not run on P2"
        else:
            infra = [f"{plat.upper()} {t}" for plat in ("p2", "p4") for t, recs in it[plat].items()
                     if any(r["exit_code"] in (125, 126, 127) and not r["signal"] for r in recs)]
            if infra and not (it["p2_fault"] or it["p4_fault"]):
                why = "infra on " + ", ".join(infra)
        it["excluded"] = why
        items.append(it)

    inc = [it for it in items if not it["excluded"]]
    out = ["# T11 analysis: P2 (QEMU arm1176) against P4 (Raspberry Pi Zero W)", "",
           "Generated by `lab/tools/t11-analyze.py` from the run records; protocol 1.13 section 3. "
           "Interpretation is in the notebook.", "",
           f"Images on the list: {len(items)}. In the comparison: {len(inc)}. "
           f"Mixed outcomes within a test (5 repeats): {len(mixed)}{' ' + str(mixed) if mixed else ''}.", ""]
    out += ["## Excluded", ""] + [f"- {it['n']} `{it['name']}` ({it['group']}): {it['excluded']}"
                                   for it in items if it["excluded"]] + [""]
    out += ["## 1. Primary: CPU fault on P2 against CPU fault on P4 (1.13)", ""]
    out += two_by_two("CPU fault (P2: SIGILL; P4: SIGILL, SIGTRAP, SIGBUS, or SIGSEGV)", inc,
                      lambda i: i["p2_fault"], lambda i: i["p4_fault"])
    out += ["## 2. As pre-registered in 1.11: P2 SIGILL against P4 SIGILL", ""]
    out += two_by_two("SIGILL only", inc, lambda i: i["p2_sigill"], lambda i: i["p4_sigill"])

    out += ["## 3. Predictive values (image level, primary classes, startup and T2 only)", ""]
    for g, want, text in (("G1", True, "P4 CPU fault"), ("G3", False, "no P4 CPU fault")):
        gi = [i for i in inc if i["group"] == g]
        k = sum(1 for i in gi if i["p4_fault"] == want)
        lo, hi = wilson(k, len(gi))
        out.append(f"- {g}: {text} in {k} of {len(gi)} ({100 * k / len(gi):.1f}%, 95% Wilson {100 * lo:.1f} to "
                   f"{100 * hi:.1f}).")
    g1 = [i for i in inc if i["group"] == "G1"]
    k = sum(1 for i in g1 if i["p4_sigill"])
    lo, hi = wilson(k, len(g1))
    out += [f"- G1, by 1.11's SIGILL-only rule: P4 SIGILL in {k} of {len(g1)} ({100 * k / len(g1):.1f}%, 95% Wilson "
            f"{100 * lo:.1f} to {100 * hi:.1f}).", ""]

    out += ["## 4. Disagreements (primary classes)", ""]
    dis = [i for i in inc if i["p2_fault"] != i["p4_fault"]]
    for i in dis:
        side = "P2 fault, P4 none" if i["p2_fault"] else "P4 fault, P2 none"
        out.append(f"- {i['n']} `{i['name']}` ({i['group']}): {side}.")
    out += ["", "## 5. Prediction scoring", ""]
    rows_by = {r["ref"]: r for r in rows}
    exact_ok, exact_n = 0, 0
    for i in items:
        if not i["p4"] or not i["p2"]:
            continue
        for t in set(i["p2"]) | set(i["p4"]):
            exact_n += 1
            a = {label(r) for r in i["p2"].get(t, [])}
            b = {label(r) for r in i["p4"].get(t, [])}
            exact_ok += a == b
    out.append(f"- 1.11, \"P4 outcome equals the P2 outcome\" (exact outcome set per test, images run on both): "
               f"{exact_ok} of {exact_n} tests equal. **Not met** for every image." if exact_ok < exact_n else
               f"- 1.11 exact: {exact_ok} of {exact_n}: met.")
    both = [i for i in inc if i["p2_fault"] or i["p4_fault"]]
    ok = sum(1 for i in both if i["p2_fault"] == i["p4_fault"])
    out.append(f"- 1.13, \"P4 CPU fault equals P2 CPU fault for every image with a CPU outcome on both\": "
               f"{ok} of {len(both)} images with a fault on either side agree. "
               + ("**Not met.**" if ok < len(both) else "Met."))
    segv = [i for i in inc if any(s in (5, 11) for s in i["p4_fault_sigs"])]
    nt2 = [i for i in segv if not i["thumb2"]]
    out.append(f"- 1.13 (weak), \"P4 SIGSEGV or SIGTRAP only in images with a Thumb-2-marked flagged file\": "
               f"{len(segv) - len(nt2)} of {len(segv)} have one. " + ("Met." if not nt2 else
               "**Not met:** " + ", ".join(f"{i['n']} `{i['name']}`" for i in nt2) + "."))
    g5 = [i for i in items if i["group"] == "G5"]
    out.append("- 1.11, G5 \"exec format error on P4\": " + "; ".join(
        f"{i['n']} `{i['name']}`: " + (", ".join(f"{t} {test_summary(r)}" for t, r in i["p4"].items()) or
                                        "not pulled (Docker: platform does not match)") +
        (" (stderr says exec format error)" if any(r.get("exec_format_error") for rs in i["p4"].values() for r in rs)
         else "") for i in g5) + ".")
    out.append("")

    out += ["## 6. Exploratory (labeled as such): P4 SIGILL against P4 SIGSEGV, by Thumb-2 tag", "",
            "Among images with a CPU fault on both. The tag says Thumb-2 was allowed in a flagged file, not that the "
            "faulting code is Thumb-2.", ""]
    bf = [i for i in inc if i["p2_fault"] and i["p4_fault"]]
    kind = lambda i: "SIGSEGV" if 11 in i["p4_fault_sigs"] else ("SIGILL" if i["p4_fault_sigs"] == [4] else
                                                                "+".join(SIG[s] for s in i["p4_fault_sigs"]))
    kinds = sorted({kind(i) for i in bf})
    out += table("P4 signal by Thumb-2-marked flagged file", ["Thumb-2 marked", "not marked"], kinds,
                 lambda r, c: sum(1 for i in bf if kind(i) == c and i["thumb2"] == (r == "Thumb-2 marked")))
    out += [""]

    out += ["## 7. Every image: exact outcomes", "",
            "| # | Group | Image | P1 signals (T7, T1) | P2 T1 | P2 T2 | P4 T1 | P4 T2 | P2 fault | P4 fault | Thumb-2 |",
            "|---|---|---|---|---|---|---|---|---|---|---|"]
    for i in items:
        p1 = ", ".join(SIG.get(s, str(s)) for s in sorted(s for s in i["p1sig"] if s)) or "none"
        cell = lambda plat, t: test_summary(i[plat][t]) if t in i[plat] else ("" if t == "T2" else "not run")
        flag = lambda v: "excl." if i["excluded"] else ("yes" if v else "no")
        out.append(f"| {i['n']} | {i['group']} | `{i['name']}` | {p1} | {cell('p2', 'T1')} | {cell('p2', 'T2')} | "
                   f"{cell('p4', 'T1')} | {cell('p4', 'T2')} | {flag(i['p2_fault'])} | {flag(i['p4_fault'])} | "
                   f"{'yes' if i['thumb2'] else 'no'} |")
    if any(i["other_sig"] for i in items):
        out += ["", "Other signals (listed apart): " + "; ".join(
            f"{i['n']} `{i['name']}`: " + ", ".join(SIG.get(s, str(s)) for s in i["other_sig"])
            for i in items if i["other_sig"]) + "."]
    out += ["", "## Follow-up (protocol 1.13.1)", "",
            "Images 64 and 66: the P4 SIGILL is at `cbz` in `frame_dummy` of `better_sqlite3.node` (fault registers, "
            "`lab/runs/2026-11-18-faultdiag-P4-3` and `-2`); QEMU arm1176 executes that CBZ and crashes later "
            "(`lab/trace/t11-look/`). See the notebook. The tables above do not change."]
    print("\n".join(out))


if __name__ == "__main__":
    main()
