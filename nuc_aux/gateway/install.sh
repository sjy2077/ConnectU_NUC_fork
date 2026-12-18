#!/bin/sh
# 一次性安装 NAT 网关到目标 Linux（可重复执行，幂等）。
# 用法：./install.sh [源目录]   源目录默认为脚本所在目录。
export PATH=/sbin:/bin:/usr/sbin:/usr/bin

SRC=${1:-$(cd "$(dirname "$0")" && pwd)}
DST=${NAT_DIR:-/root/nat}

mkdir -p "$DST"

cp -f "$SRC/nat-up.sh" "$SRC/nat-watch.sh" "$DST/"
if [ ! -f "$DST/udhcpd.conf" ]; then
	cp -f "$SRC/udhcpd.conf.example" "$DST/udhcpd.conf"
fi
cp -f "$SRC/S44nat" /etc/init.d/S44nat

chmod 755 "$DST/nat-up.sh" "$DST/nat-watch.sh" /etc/init.d/S44nat

# sysvinit 板子：init.d 下的脚本必须有 rcS.d 软链接才会开机执行
ln -sf ../init.d/S44nat /etc/rcS.d/S44nat 2>/dev/null || true

echo "installed: $DST/{nat-up.sh,nat-watch.sh,udhcpd.conf}, /etc/init.d/S44nat, /etc/rcS.d/S44nat"
echo "按需先改 $DST/udhcpd.conf 与 nat-up.sh 的环境变量，再 /etc/init.d/S44nat start"
