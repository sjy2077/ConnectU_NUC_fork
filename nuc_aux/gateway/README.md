# gateway — 单认证 IP 多设备共享（NAT 网关）

在已经跑通二层认证的 Linux 盒子上，把 LAN 口下挂的多台设备通过 NAT 共享
WAN 口这一个已认证 IP 出网。本目录是从 EK140P 板子上实测过的 NAT 方案
抽象出来的通用脚本，与主执行器 `nuc_executor` 配合使用：

```
内网设备（笔记本/路由器/摄像头…）
   │  LAN 口（eth1，192.168.10.1/24，udhcpd 下发地址）
   ▼
板子本机 ── nat-up.sh：ip_forward + MASQUERADE + FORWARD + DNS DNAT
   │  WAN 口（eth0）
   ▼
校园网锐捷认证（mentohust / nuc_executor）→ 公网
```

## 文件

| 文件 | 作用 |
|---|---|
| `nat-up.sh` | 幂等下发 NAT / 转发 / DNS 规则；参数全部可用环境变量覆盖 |
| `nat-watch.sh` | 60s 常驻看护：规则被清、udhcpd 退出就补回 |
| `udhcpd.conf.example` | LAN 侧 DHCP 地址池 / 网关 / DNS 模板，部署时复制为 `udhcpd.conf` |
| `S44nat` | SysV 开机自启脚本（stop/start/restart），排在认证脚本之后 |
| `install.sh` | 一键安装到 `/root/nat/` 并建 `rcS.d` 软链接，可重复执行 |

## 参数（环境变量）

| 变量 | 默认值 | 说明 |
|---|---|---|
| `WAN` | `eth0` | 已认证出口网卡 |
| `LAN` | `eth1` | 接内网设备的网卡 |
| `LAN_IP` | `192.168.10.1` | 板子 LAN 口地址，也是内网网关 |
| `LAN_MASK` | `255.255.255.0` | 无 `ip` 命令时的回退掩码 |
| `DNS1` / `DNS2` | `223.5.5.5` / `119.29.29.29` | 内网下发与 DNS 劫持的上游 DNS；`DNS1` 留空则不做 53 端口 DNAT |
| `EXTRA_ADDRS` | 空 | LAN 口额外地址（空格分隔，CIDR），如摄像头 APIPA 段 |

## 部署（目标 Linux）

```sh
# 1. 安装（脚本默认落到 /root/nat）
cd gateway
./install.sh

# 2. 按实际网段改 DHCP 配置
vi /root/nat/udhcpd.conf

# 3. 如需自定义网卡/网段，用环境变量起
WAN=eth0 LAN=eth1 LAN_IP=192.168.10.1 /root/nat/nat-up.sh

# 4. 开机自启由 S44nat 接管；手动起看护：
/etc/init.d/S44nat start
```

## 前置条件与边界（务必先看）

1. **只适用于 Linux**。Windows 共享上网走系统 ICS（Internet 连接共享），
   路由器共享走 OpenWrt / 老毛子内置认证；本目录脚本不用于 Windows。
2. **必须有 iptables（或 nftables 兼容层）和 nat / conntrack 内核模块**。
   缺 `iptables` 时 `nat-up.sh` 只告警、规则不会加载；缺 nat/conntrack 模块时
   MASQUERADE 不生效，内网设备仍出不了网。Buildroot 精简固件常缺这两样。
3. **WAN 必须先认证上线**。NAT 只做地址伪装，不替代认证；认证由上层
   `nuc_executor` / mentohust 完成，本目录脚本在其后启动。
4. **服务端私接 / 多终端检测**是服务端策略，脚本无法保证绕过。锐捷侧若开启
   防多网卡、多 MAC、私接路由探测，共享仍可能被拒；兼容客户端的使用请遵守
   本校网络管理规定，风险自负。
5. DHCP 由 `udhcpd` 服务 LAN 侧；目标系统没有 udhcpd 时，内网设备需手动
   配同网段静态地址、网关指向 `LAN_IP`。

## 实测留底（EK140P）

板子 `/root/nat/` 上最初的实现：`nat-up.sh`（MASQUERADE + FORWARD + DNS DNAT）、
`udhcpd.conf`（192.168.10.100–200，静态绑定摄像头）、`nat-watch.sh` 60s 看护、
`S44nat` 开机自启。当前板子固件里 **iptables 用户态缺失**（`iptables: applet not found`），
NAT 规则实际未加载；本目录脚本已按通用 Linux 抽象，目标机器需先补齐 iptables 与
nat/conntrack 模块再验证。
