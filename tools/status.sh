#!/bin/sh
# Study status at a glance: scans, Docker Hub allowance, running jobs, boards, git.
#   tools/status.sh
# Board SSH targets come from ~/.config/armv6-image-study/boards.env (name=user@host,
# private, outside the repo). Read-only everywhere: one free HEAD request to Docker
# Hub, and read-only commands on each board.
cd "$(dirname "$0")/.." || exit 1
now=$(date -u +%s)
echo "== $(date -u +%Y-%m-%dT%H:%M:%SZ)"

echo "== tier 1 scan"
total=$(grep -vc '^#' data/tier1-sample.txt)
done_n=$(ls results/tier1 2>/dev/null | wc -l)
echo "results: $done_n of $total tags"
for log in logs/scan-tier1.log logs/scan-tier1-nonhub.log; do
  [ -f "$log" ] || continue
  age=$(( now - $(stat -c %Y "$log") ))
  last=$(grep -E '^(scanning|rate limited|clean|broken|end )' "$log" | tail -1 | cut -c1-90)
  echo "$(basename "$log"): last line ${age}s ago: $last"
done
running=$(pgrep -fc '^python3 -E -s .*scan.py' || true)
echo "scan processes running: $running"

echo "== Docker Hub allowance (free HEAD request)"
python3 -E -s -c '
import sys; sys.path.insert(0, ".")
from armv6scan.registry import Registry, ACCEPT_MANIFEST
r = Registry("registry-1.docker.io", "library/alpine", min_remaining=0)
h = r._open("/manifests/latest", ACCEPT_MANIFEST, "HEAD").headers
print("remaining", h.get("ratelimit-remaining"), "of", h.get("ratelimit-limit"))
' 2>&1 | tail -1

echo "== other study jobs"
jobs=$(pgrep -af 'lab/harness/|lab/tools/trace.py|armv6scan[.](enrich|scanfs|candidates)' | grep -v pgrep | cut -c1-100)
echo "${jobs:-none}"

echo "== boards"
boards=$HOME/.config/armv6-image-study/boards.env
if [ -f "$boards" ]; then
  grep -E '^[a-z0-9]+=' "$boards" | while IFS='=' read -r name target; do
    out=$(ssh -n -o BatchMode=yes -o ConnectTimeout=8 "$target" \
      'echo "$(vcgencmd measure_temp) $(vcgencmd get_throttled) load=$(cut -d" " -f1 /proc/loadavg) containers=$(docker ps -q | wc -l) state=$(systemctl is-system-running)"' 2>/dev/null) \
      || out="unreachable"
    echo "$name: $out"
  done
else
  echo "no boards file"
fi

echo "== git"
TZ=UTC git log -1 --format='last commit %h %ad UTC %s' --date=format-local:%H:%M
echo "uncommitted files: $(git status --porcelain | wc -l)"
