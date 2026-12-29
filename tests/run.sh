#!/bin/sh
# SPDX-License-Identifier: MIT
# Validate configuration and the staged installation without hardware access.
set -eu
here=$(cd "$(dirname "$0")/.." && pwd)
stage=$(mktemp -d)
trap 'rm -rf "$stage"' EXIT HUP INT TERM
make -s -C "$here" install DESTDIR="$stage"
nm=$stage/usr/lib/NetworkManager/conf.d/80-aurora-neo-mt7932.conf
passed=0
check() { "$@"; passed=$((passed + 1)); }
# Check each setting in its own section. Both interfaces share a driver.
setting() {
	awk -v section="[$1]" -v key="$2" '
		/^\[/ { active = ($0 == section) }
		active && index($0, key "=") == 1 { print substr($0, length(key) + 2) }
	' "$nm"
}
check test "$(setting device-aurora-neo-mt7932 match-device)" = driver:mt7932-fullmac,driver:mt7932-softmac
check test "$(setting device-aurora-neo-mt7932 wifi.scan-rand-mac-address)" = no
check test "$(setting connection-aurora-neo-mt7932 match-device)" = driver:mt7932-fullmac,driver:mt7932-softmac
check test "$(setting connection-aurora-neo-mt7932 wifi.cloned-mac-address)" = permanent
check test "$(setting device-aurora-awdl match-device)" = 'interface-name:awdl*'
check test "$(setting device-aurora-awdl managed)" = no
check test "$(grep -c '^[[:space:]]*managed[[:space:]]*=' "$nm")" = 1
check test "$(grep -c '^[[:space:]]*stop-match[[:space:]]*=' "$nm")" = 0
check cmp "$here/network/networkmanager.conf" "$nm"
check test ! -e "$stage/usr/share/libinput"
# The choice of the Wi-Fi driver. Installing it enables nothing.
unit=$stage/usr/lib/systemd/system/aurora-wifi-driver.service
check test -x "$stage/usr/bin/aurora-wifi-driver"
check grep -qx 'ExecStart=/usr/bin/aurora-wifi-driver start' "$unit"
check test "$(find "$stage" -type l | wc -l)" -eq 0
check test "$(find "$stage" -type f | wc -l)" -eq 3
make -s -C "$here" install DESTDIR="$stage/other" PREFIX=/nix/store/x
check grep -qx 'ExecStop=/nix/store/x/bin/aurora-wifi-driver stop' "$stage/other/nix/store/x/lib/systemd/system/aurora-wifi-driver.service"
if command -v python3 > /dev/null; then check python3 -W ignore "$here/tests/test_wifi_driver.py"; fi
echo "passed $passed checks"
