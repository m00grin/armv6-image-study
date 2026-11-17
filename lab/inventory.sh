#!/bin/sh
# Baseline inventory of a test board. Read-only.
#
#   ssh <user>@<board> 'sh -s' < lab/inventory.sh > lab/<board>/<date>-baseline.txt
#
# Prints what determines test behaviour (CPU, kernel, firmware, OS image, Docker,
# packages) and deliberately leaves out anything identifying: no IP or MAC
# addresses, user names, SSIDs, or serial numbers.

section() { printf '\n## %s\n' "$1"; }

echo "# Baseline inventory"
echo "taken_utc: $(date -u '+%Y-%m-%dT%H:%M:%SZ')"
echo "booted_utc: $(date -u -d "@$(( $(date +%s) - $(cut -d. -f1 /proc/uptime) ))" '+%Y-%m-%dT%H:%M:%SZ')"

section "Board and CPU"
tr -d '\0' < /proc/device-tree/model; echo
grep -m1 -E '^(model name|Processor)' /proc/cpuinfo
grep -m1 '^Features' /proc/cpuinfo
grep -m1 '^CPU architecture' /proc/cpuinfo
echo "uname -m: $(uname -m)"
echo "dpkg arch: $(dpkg --print-architecture)"

section "Kernel and firmware"
uname -srv
vcgencmd version

section "OS image"
cat /boot/firmware/issue.txt
grep -E '^(PRETTY_NAME|VERSION_ID|VERSION_CODENAME)=' /etc/os-release

section "Docker"
docker version --format 'client {{.Client.Version}} ({{.Client.Os}}/{{.Client.Arch}})
server {{.Server.Version}} ({{.Server.Os}}/{{.Server.Arch}})'
docker info --format 'storage driver: {{.Driver}}
cgroup: v{{.CgroupVersion}} {{.CgroupDriver}}
runtimes default: {{.DefaultRuntime}}'
echo "containerd: $(dpkg-query -W -f='${Version}' containerd 2>/dev/null)"
echo "runc: $(dpkg-query -W -f='${Version}' runc 2>/dev/null)"

section "Installed packages (name version arch)"
dpkg-query -W -f='${Package} ${Version} ${Architecture}\n' | sort
