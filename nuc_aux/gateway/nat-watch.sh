#!/bin/sh
# NAT 网关看护：60 秒一轮，规则被清 / udhcpd 挂掉就补回。
# 由 S44nat（或目标系统等价的开机脚本）拉起，后台常驻。
export PATH=/sbin:/bin:/usr/sbin:/usr/bin

DIR=$(cd "$(dirname "$0")" && pwd)
DHCPD=${DHCPD:-udhcpd}
DHCPD_CONF=${DHCPD_CONF:-$DIR/udhcpd.conf}
LAN_IP=${LAN_IP:-192.168.10.1}
PIDF=/var/run/udhcpd.pid

while true; do
	"$DIR/nat-up.sh" >/dev/null 2>&1

	if command -v "$DHCPD" >/dev/null 2>&1; then
		if [ -f "$PIDF" ] && kill -0 "$(cat "$PIDF")" 2>/dev/null; then
			:
		else
			"$DHCPD" -I "$LAN_IP" "$DHCPD_CONF" >/dev/null 2>&1
		fi
	fi

	sleep 60
done
