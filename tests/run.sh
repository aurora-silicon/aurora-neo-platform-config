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
check test "$(setting device-aurora-neo-mt7932 match-device)" = driver:mt7932-fullmac
check test "$(setting device-aurora-neo-mt7932 wifi.scan-rand-mac-address)" = no
check test "$(setting connection-aurora-neo-mt7932 match-device)" = driver:mt7932-fullmac
check test "$(setting connection-aurora-neo-mt7932 wifi.cloned-mac-address)" = permanent
check test "$(setting connection-aurora-neo-mt7932 wifi.powersave)" = 3
check test "$(setting device-aurora-awdl match-device)" = 'interface-name:awdl*'
check test "$(setting device-aurora-awdl managed)" = no
check test "$(grep -c '^[[:space:]]*managed[[:space:]]*=' "$nm")" = 1
check test "$(grep -c '^[[:space:]]*stop-match[[:space:]]*=' "$nm")" = 0
check cmp "$here/network/networkmanager.conf" "$nm"
check test ! -e "$stage/usr/share/libinput"
check test "$(find "$stage" -type f | wc -l)" -eq 1
echo "passed $passed checks"
