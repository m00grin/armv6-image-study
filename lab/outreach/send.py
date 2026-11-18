#!/usr/bin/env python3
"""Post the approved disclosure drafts (decision in chat: "Yes, send all").

    python3 -E -s lab/outreach/send.py --dry-run
    python3 -E -s lab/outreach/send.py            (posts; appends each result to sent.jsonl)

Reads lab/outreach/disclosure-drafts.md exactly as reviewed: each "## " section is
one target; the body is the section's quoted block with the "> " prefix removed.
Issues are opened with `gh issue create`; the NetAlertX section is posted as a
comment on issue #1694 with `gh issue comment`. Targets already in sent.jsonl
are skipped, so a rerun never posts twice. Waits between posts.
"""

import json
import os
import re
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
DRAFTS = os.path.join(HERE, "disclosure-drafts.md")
SENT = os.path.join(HERE, "sent.jsonl")
WAIT_S = 25


def sections():
    text = open(DRAFTS).read()
    for block in re.split(r"^## ", text, flags=re.M)[1:]:
        lines = block.split("\n")
        header = lines[0].strip()
        repo = header.split(" ")[0]
        title = next((ln.split("**Title:**", 1)[1].strip() for ln in lines if ln.startswith("**Title:**")), None)
        quoted = [ln for ln in lines[1:] if ln.startswith(">")]
        body = "\n".join(ln[2:] if ln.startswith("> ") else ln[1:] for ln in quoted).strip() + "\n"
        kind = "comment" if header.startswith("netalertx/") else "issue"
        if title:
            title = title.replace("`", "")
        yield {"target": header, "repo": repo, "kind": kind, "title": title, "issue": 1694 if kind == "comment" else None,
               "body": body}


def main():
    dry = "--dry-run" in sys.argv
    done = set()
    if os.path.exists(SENT):
        done = {json.loads(ln)["target"] for ln in open(SENT) if ln.strip()}
    items = list(sections())
    for i, s in enumerate(items):
        assert "[publish date]" not in s["body"] and "<date>" not in s["body"], f"no publish date in {s['target']}"
        assert s["kind"] == "comment" or s["title"], f"no title for {s['target']}"
        if any(s["repo"] == x for x in sys.argv[sys.argv.index("--skip") + 1:]) if "--skip" in sys.argv else False:
            print(f"skip (asked): {s['target']}", flush=True)
            continue
        if s["target"] in done:
            print(f"skip (already sent): {s['target']}", flush=True)
            continue
        if dry:
            print(f"{s['kind']:7} {s['repo']:45} {len(s['body']):5} chars  {s['title'] or '#1694'}", flush=True)
            continue
        if s["kind"] == "issue":
            cmd = ["gh", "issue", "create", "--repo", s["repo"], "--title", s["title"], "--body-file", "-"]
        else:
            cmd = ["gh", "issue", "comment", str(s["issue"]), "--repo", s["repo"], "--body-file", "-"]
        r = subprocess.run(cmd, input=s["body"], capture_output=True, text=True)
        rec = {"target": s["target"], "repo": s["repo"], "kind": s["kind"], "exit": r.returncode,
               "url": r.stdout.strip().splitlines()[-1] if r.stdout.strip() else None, "stderr": r.stderr.strip()[-300:],
               "sent_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
        if r.returncode == 0:
            with open(SENT, "a") as f:
                f.write(json.dumps(rec) + "\n")
        print(f"{'ok ' if r.returncode == 0 else 'ERR'} {s['repo']}: {rec['url'] or rec['stderr']}", flush=True)
        if r.returncode != 0:
            print("stopping at the first error", flush=True)
            return 1
        if i < len(items) - 1:
            time.sleep(WAIT_S)
    return 0


if __name__ == "__main__":
    sys.exit(main())
