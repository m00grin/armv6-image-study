#!/bin/sh
# Full baseline inventory of a test board. Read-only.
#
#   ssh <user>@<board> 'sh -s' < lab/inventory.sh > lab/<board>/<date>-baseline.txt
#
# Records everything about the machine that could affect test behaviour or
# reproducibility: board, CPU, clocks, power, storage, boot configuration,
# kernel, OS, services, emulation handlers, Docker, and every installed package.
#
# Deliberately left out: serial numbers, CIDs, IP and MAC addresses, UUIDs,
# host names, user names, SSIDs, cloud-init instance IDs, and the time zone. A final filter masks MAC
# addresses and UUIDs in case any command prints one.

section() { printf '\n## %s\n' "$1"; }
show() { if [ -e "$1" ]; then echo "### $1"; grep -v -E '^\s*(#|$)' "$1"; else echo "### $1: not present"; fi; }

main() {
echo "# Baseline inventory"
echo "taken_utc: $(date -u '+%Y-%m-%dT%H:%M:%SZ')"
echo "booted_utc: $(date -u -d "@$(( $(date +%s) - $(cut -d. -f1 /proc/uptime) ))" '+%Y-%m-%dT%H:%M:%SZ')"

section "Board"
echo "model: $(tr -d '\0' < /proc/device-tree/model)"
echo "compatible: $(tr '\0' ' ' < /proc/device-tree/compatible)"
echo "cpus online: $(nproc)"
grep -E '^(MemTotal|SwapTotal):' /proc/meminfo

section "CPU (/proc/cpuinfo, serial omitted)"
grep -v -E '^Serial' /proc/cpuinfo

section "CPU frequency"
c=/sys/devices/system/cpu/cpu0/cpufreq
for f in scaling_governor cpuinfo_min_freq cpuinfo_max_freq scaling_min_freq scaling_max_freq; do
    printf '%s: %s\n' "$f" "$(cat $c/$f 2>/dev/null || echo n/a)"
done

section "Firmware measurements (vcgencmd)"
for v in "version" "get_throttled" "measure_temp" "measure_clock arm" "measure_clock core" \
         "measure_volts core" "get_mem arm" "get_mem gpu"; do
    printf '%s: ' "$v"; vcgencmd $v 2>&1 | tr '\n' ' '; echo
done

section "Firmware settings (vcgencmd get_config)"
vcgencmd get_config int 2>&1
vcgencmd get_config str 2>&1

section "Storage: boot SD card (serial number and CID omitted)"
d=/sys/block/mmcblk0/device
for f in type name manfid oemid date hwrev fwrev; do
    printf '%s: %s\n' "$f" "$(cat $d/$f 2>/dev/null || echo n/a)"
done
echo "size_bytes: $(( $(cat /sys/block/mmcblk0/size) * 512 ))"

section "Storage: partitions and mounts"
lsblk -b -o NAME,SIZE,TYPE,FSTYPE,MOUNTPOINTS
findmnt -n -o TARGET,FSTYPE,OPTIONS /
findmnt -n -o TARGET,FSTYPE,OPTIONS /boot/firmware
df -B1 --output=target,size,used,avail / /boot/firmware
echo "swap:"; cat /proc/swaps

section "Boot configuration"
show /boot/firmware/config.txt
show /boot/firmware/cmdline.txt

section "Kernel"
uname -srvm
echo "cmdline: $(cat /proc/cmdline)"
echo "tainted: $(cat /proc/sys/kernel/tainted)"
if [ -e /proc/config.gz ]; then echo "config: /proc/config.gz present"; else echo "config: /proc/config.gz not present"; fi
echo "modules loaded:"; lsmod | tail -n +2 | awk '{print "  " $1}' | sort

section "OS image and release"
show /boot/firmware/issue.txt
cat /etc/os-release
echo "debian_version: $(cat /etc/debian_version)"
echo "dpkg arch: $(dpkg --print-architecture)"
echo "foreign archs: $(dpkg --print-foreign-architectures | tr '\n' ' ')"

section "APT sources"
for f in /etc/apt/sources.list /etc/apt/sources.list.d/*; do show "$f"; done

section "Time sync (time zone omitted)"
timedatectl show -p NTP -p NTPSynchronized -p CanNTP 2>&1

section "Services"
echo "running:"; systemctl list-units --type=service --state=running --no-legend --plain | awk '{print "  " $1}'
echo "enabled:"; systemctl list-unit-files --state=enabled --no-legend --plain | awk '{print "  " $1}'

section "Network interfaces (names and drivers only; no addresses)"
for i in /sys/class/net/*; do
    n=$(basename "$i")
    drv=$(basename "$(readlink -f "$i/device/driver" 2>/dev/null)" 2>/dev/null)
    echo "$n: driver=${drv:-none} state=$(cat "$i/operstate")"
done

section "Emulation handlers (binfmt_misc)"
ls /proc/sys/fs/binfmt_misc/ | grep -v -E '^(register|status)$' || echo "none"

section "Docker"
docker version 2>&1
echo
docker info 2>&1 | grep -v -E '^\s*(ID|Name|NodeID|Node Address|Docker Root Dir|Labels|HTTP Proxy|HTTPS Proxy|No Proxy):'
show /etc/docker/daemon.json
echo "containerd: $(dpkg-query -W -f='${Version}' containerd 2>/dev/null)"
echo "runc: $(dpkg-query -W -f='${Version}' runc 2>/dev/null)"

section "Python on the host (images bring their own)"
python3 --version 2>&1

section "Installed packages (name version arch)"
dpkg-query -W -f='${Package} ${Version} ${Architecture}\n' | sort
}

main 2>&1 | sed -E \
    -e 's/([0-9a-fA-F]{2}:){5}[0-9a-fA-F]{2}/<mac>/g' \
    -e 's/[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}/<uuid>/g' \
    -e 's/(PARTUUID|UUID)=[^ ]+/\1=<id>/g' \
    -e 's/(ds=nocloud;i=)[^ ]+/\1<instance-id>/g'
