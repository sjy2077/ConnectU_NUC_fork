# nuc_aux — 中北大学有线墙口二级认证辅助程序

本目录是 fork 仓库 [`ConnectU_NUC_fork`](../README.md) 内维护的二层认证辅助程序，对接上游
[`Tang-haohan/ConnectU`](https://github.com/Tang-haohan/ConnectU) v1.3 的 `drivers/external`
外部驱动边界。

主仓库只做 HTTP/HTTPS Web 门户认证；中北大学有线墙口走锐捷私有二层 Supplicant 协议，
其执行器、进程看护与状态解析独立维护在这里，不在上游主仓内实现。

## 架构

```
ConnectU 核心（上游主仓）
  └─ drivers/external/driver.py 构造请求 payload
        │  { school_id, school_name, protocol, program, arguments, username, options }
        ▼
本目录 nuc_executor（二级执行器）
  └─ mentohust 兼容客户端（外部程序，需自行安装/编译）
```

## 目录结构

```
nuc_aux/
  src/
    run.py                 # 统一入口（源码运行 / PyInstaller 打包入口）
    nuc_executor/
      executor.py          # 入口：接收 payload、调用 mentohust、回传统一结果
      mentohust.py         # 进程封装、参数映射、日志状态解析
  schools/nuc/config.toml  # 学校配置（external / ruijie-l2）
  demo/                    # mock 演示，不连校园网即可跑通链路
  gateway/                 # 可选：单认证 IP 多设备共享的 Linux NAT 网关脚本
  build/
    build-linux.sh         # Linux 一键构建
    build-windows.bat      # Windows 一键构建
  requirements.txt
```

## 快速开始（源码跑 demo，不连校园网）

```bash
# Linux（在 nuc_aux/ 目录下）
cd demo
PYTHONPATH=../src CONNECTU_PASSWORD=demo123456 python3 ../src/run.py < payload.json
```

```bat
:: Windows（在 nuc_aux\ 目录下）
cd demo
set PYTHONPATH=..\src
set CONNECTU_PASSWORD=demo123456
python ..\src\run.py < payload.json
```

成功返回 `{"success": true, "state": "success"}`，退出码 0。

## 从源码构建各平台

### Linux（x86_64）

```bash
./build/build-linux.sh
# 产物：dist/linux/nuc-executor
```

### Windows（x86_64）

在 Windows 机器上：

```bat
build\build-windows.bat
:: 产物：dist\windows\nuc-executor.exe
```

> PyInstaller **不支持交叉编译**：Windows `.exe` 必须在 Windows 机器上构建，
> Linux ELF 必须在 Linux 上构建。源码是同一份，产物按平台分开。

## 平台与架构矩阵

| 目标设备 | 推荐运行方式 | 备注 |
|---|---|---|
| Linux 桌面 / 服务器（x86_64） | PyInstaller ELF 或直接跑源码 | 二层抓包需 root/管理员权限 |
| Windows 桌面（x86_64） | PyInstaller `.exe` 或直接跑源码 | 后端 mentohust 的 Windows 适配未真机验证 |
| ARM/MIPS 开发板（如 i.MX6ULL、玩客云） | 直接跑源码 `python3 src/run.py` | 通常不在板子上跑 PyInstaller；可按需交叉编译静态二进制 |
| 路由器 / 无 Python 环境设备 | 暂不支持 | 需另编静态二进制，列入待办 |

> 二层认证依赖底层抓包（libpcap / WinPcap/Npcap）。设备能联网（ping 通）不等于
> 认证链路可用；是否支持取决于后端兼容客户端与本机权限，不只是操作系统。

## 可选：单认证 IP 多设备共享（NAT 网关）

盒子认证上线后，若要让 LAN 口下挂的多台设备共享这一个已认证 IP 出网，
使用 [`gateway/`](./gateway/README.md) 下的 Linux NAT 脚本：MASQUERADE 地址伪装、
FORWARD 转发、DNS 劫持、udhcpd 内网 DHCP 与 60s 看护。

- 仅 Linux；Windows 共享走系统 ICS，路由器共享走 OpenWrt 等内置认证方案；
- 目标机器必须装有 iptables（或 nftables 兼容层）并带 nat/conntrack 内核模块；
- NAT 只做伪装，不替代认证；服务端私接/多终端检测仍可能拒绝共享。

## 后端依赖（mentohust）

执行器只做协议封装、进程看护与状态解析，真实认证由外部 `mentohust` 兼容客户端完成：

- 目标机器需装好可用的 mentohust（或兼容的 wpa_supplicant / 802.1X 后端）；
- 具备二层抓包所需权限；
- 认证参数对照学校实测：`-a 1`（锐捷组播）、`-d 0`（认证前已由系统 DHCP 取地址）、
  `-v 0.00`（兼容 xrgsu）、`-l 0`（失败无限重试）。

### 参数映射

| 配置 / 运行时 | mentohust 开关 | 说明 |
|---|---|---|
| `external.nic` / `options.nic` | `-n` | 绑定的有线网卡 |
| `username` | `-u` | 认证账号（学号） |
| 环境变量 `CONNECTU_PASSWORD` | `-p` | 密码（不落地到配置/日志） |
| `arguments` | `-a` `-d` `-v` `-l` `-t` `-e` `-r` | 组播 / DHCP / 版本 / 重试 / 超时 / 心跳 / 重连 |

## 安全边界

- 密码不写入配置文件、仓库、日志与标准输出；
- mentohust 自身通过命令行 `-p` 接收密码，密码会出现在其子进程命令行，
  这是该客户端的既有局限，本机其他进程理论上可见；不要在不受信任的多用户机器上使用；
- 兼容客户端的使用请遵守本校网络管理规定。

## 待办 / 未验证

- [ ] 在板子 / 本机真机跑通一次完整认证，回填 `verified` 与实测状态关键词；
- [ ] 补充 mentohust 在目标架构上的编译 / 安装脚本；
- [ ] 评估 wpa_supplicant（标准 802.1X）作为另一 protocol 后端；
- [ ] 看护循环里补默认路由兜底（对照板子 rj-watch.sh）；
- [ ] 评估无 Python 环境的静态二进制构建路径。
