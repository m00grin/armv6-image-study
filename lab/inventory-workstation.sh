#!/bin/sh
# Baseline inventory of the workstation that runs the scanner and the emulated
# tests. Read-only. Run locally:
#
#   sh lab/inventory-workstation.sh > lab/workstation/<date>-baseline.txt
#
# Records what affects scanning and emulation: OS, kernel, CPU, memory, Docker,
# QEMU and its binfmt registration, and Python. It does not list unrelated
# software on the machine, personal container and image counts, or local
# network settings. Host name, user name, home path, serial numbers, addresses,
# and UUIDs are masked.

section() { printf '\n## %s\n' "$1"; }

main() {
echo "# Workstation baseline inventory"
echo "taken_utc: $(date -u '+%Y-%m-%dT%H:%M:%SZ')"

section "OS"
grep -E '^(PRETTY_NAME|NAME|VERSION_ID|VERSION_CODENAME|ID|ID_LIKE)=' /etc/os-release
if [ -e /etc/upstream-release/lsb-release ]; then echo "upstream:"; cat /etc/upstream-release/lsb-release; fi
uname -srvm

section "CPU and memory"
lscpu | grep -E '^(Architecture|Model name|Vendor ID|CPU\(s\)|Thread\(s\) per core|Core\(s\) per socket|Socket\(s\)|CPU max MHz|Virtualization):'
grep -E '^MemTotal:' /proc/meminfo

section "QEMU user-mode emulation"
qemu-arm-static --version | head -1
echo "CPU models available:"; qemu-arm-static -cpu help | tail -n +2 | tr -s ' \n' ' '; echo
echo "binfmt handlers: $(ls /proc/sys/fs/binfmt_misc/ | grep -v -E '^(register|status)$' | tr '\n' ' ')"
if [ -e /proc/sys/fs/binfmt_misc/qemu-arm ]; then echo "### qemu-arm"; cat /proc/sys/fs/binfmt_misc/qemu-arm; fi

section "Docker"
docker version 2>&1
echo
docker info 2>&1 | grep -v -E '^\s*(ID|Name|NodeID|Node Address|Docker Root Dir|Labels|HTTP Proxy|HTTPS Proxy|No Proxy|Username|Registry|Containers|Running|Paused|Stopped|Images|Default Address Pools|Base):'

section "Test-relevant package versions"
for p in docker.io docker-ce docker-ce-cli containerd containerd.io runc qemu-user-static binfmt-support zstd; do
    v=$(dpkg-query -W -f='${Version}' "$p" 2>/dev/null)
    [ -n "$v" ] && echo "$p $v"
done

section "Python"
python3 --version
}

host=$(hostname)
user=$(id -un)
main 2>&1 | sed -E \
    -e "s#$HOME#<home>#g" \
    -e "s/$host/<host>/g" \
    -e "s/\b$user\b/<user>/g" \
    -e 's/([0-9a-fA-F]{2}:){5}[0-9a-fA-F]{2}/<mac>/g' \
    -e 's/[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}/<uuid>/g'
