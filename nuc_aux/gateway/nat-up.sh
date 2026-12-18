#!/bin/sh
# NAT 网关：把 LAN 口内网设备的流量伪装成 WAN 口（已认证出口）出去，实现“一个认证 IP 带多台设备”。
#
# 前置条件：
#   - root 运行；
#   - WAN 口已由主执行器（nuc_executor / mentohust）完成认证并拿到默认路由；
#   - 系统装有 iptables，且内核带 nat / conntrack 模块（缺一则规则加载不了，脚本只告警不退出）。
#
# 所有参数可用环境变量覆盖；脚本幂等，重复执行不会叠加规则。
export PATH=/sbin:/bin:/usr/sbin:/usr/bin

WAN=${WAN:-eth0}
LAN=${LAN:-eth1}
LAN_IP=${LAN_IP:-192.168.10.1}
LAN_MASK=${LAN_MASK:-255.255.255.0}
# 内网下发 / DNS 劫持使用的上游 DNS；留空则不做 53 端口 DNAT
DNS1=${DNS1:-223.5.5.5}
DNS2=${DNS2:-119.29.29.29}
# LAN 口额外地址（空格分隔，CIDR），例如摄像头 APIPA 段、旧内网段；默认为空
EXTRA_ADDRS=${EXTRA_ADDRS:-}

log() { echo "[$(date '+%Y-%m-%d %H:%M:%S')] $*"; }

if [ "$(id -u)" -ne 0 ]; then
	echo "需要 root 运行" >&2
	exit 1
fi

if ! command -v iptables >/dev/null 2>&1; then
	log "警告：未找到 iptables，NAT / 转发规则无法加载（目标系统需安装 iptables 或 nftables 兼容层）"
fi

# 1. 开启 IPv4 转发
echo 1 > /proc/sys/net/ipv4/ip_forward 2>/dev/null || \
	log "警告：写 /proc/sys/net/ipv4/ip_forward 失败"

# 2. LAN 口拉起并幂等补地址
if command -v ip >/dev/null 2>&1; then
	ip link set "$LAN" up 2>/dev/null || ifconfig "$LAN" up 2>/dev/null
	ip addr show "$LAN" 2>/dev/null | grep -q "${LAN_IP}/" || \
		ip addr add "${LAN_IP}/24" dev "$LAN" 2>/dev/null
	for a in $EXTRA_ADDRS; do
		ip addr show "$LAN" 2>/dev/null | grep -q "$a" || \
			ip addr add "$a" dev "$LAN" 2>/dev/null
	done
else
	ifconfig "$LAN" "$LAN_IP" netmask "$LAN_MASK" up
fi

# 3. NAT 伪装 + 转发规则（-C 先查再加，幂等）
iptables -t nat -C POSTROUTING -o "$WAN" -j MASQUERADE 2>/dev/null \
	|| iptables -t nat -A POSTROUTING -o "$WAN" -j MASQUERADE

iptables -C FORWARD -i "$LAN" -o "$WAN" -j ACCEPT 2>/dev/null \
	|| iptables -A FORWARD -i "$LAN" -o "$WAN" -j ACCEPT

iptables -C FORWARD -i "$WAN" -o "$LAN" -m state --state RELATED,ESTABLISHED -j ACCEPT 2>/dev/null \
	|| iptables -A FORWARD -i "$WAN" -o "$LAN" -m state --state RELATED,ESTABLISHED -j ACCEPT

# 4. 内网 DNS 劫持到上游 DNS（可选；DNS1 为空则跳过）
if [ -n "$DNS1" ]; then
	iptables -t nat -C PREROUTING -i "$LAN" -p udp --dport 53 -j DNAT --to-destination "$DNS1" 2>/dev/null \
		|| iptables -t nat -A PREROUTING -i "$LAN" -p udp --dport 53 -j DNAT --to-destination "$DNS1"
	iptables -t nat -C PREROUTING -i "$LAN" -p tcp --dport 53 -j DNAT --to-destination "$DNS1" 2>/dev/null \
		|| iptables -t nat -A PREROUTING -i "$LAN" -p tcp --dport 53 -j DNAT --to-destination "$DNS1"
fi

log "NAT 规则已应用: WAN=$WAN LAN=$LAN LAN_IP=$LAN_IP DNS1=$DNS1"
