"""mentohust 兼容客户端的进程封装、参数映射与状态解析。

安全约束：
- 账号只来自请求，密码只从环境变量/标准输入进入本模块；
- 密码不写进配置文件、日志、标准输出；
- mentohust 自身接口通过 `-p` 接收密码，密码会出现在其子进程命令行，
  这是该客户端的既有局限，本模块不额外回显、不留存。
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path
from typing import Any

# 日志关键词 -> 状态标记（对照板子实测，服务端提示为 GBK/GB18030）
_STATUS_KEYWORDS = [
    ("认证成功", "success"),
    ("认证失败", "fail"),
    ("认证掉线", "offline"),
    ("认证已退出", "idle"),
    ("发送心跳包", "online"),
    ("寻找服务器", "authing"),
    ("发送用户名", "authing"),
    ("发送密码", "authing"),
    ("正在获取IP", "authing"),
    ("打开网卡", "error"),
    ("获取MAC", "error"),
    ("捕获数据包失败", "error"),
    ("打开libpcap失败", "error"),
]


def classify(lines: list[str]) -> tuple[str, str]:
    """从日志尾部往前找最近的状态标记，返回 (state, detail)。"""
    state, detail = "idle", ""
    for line in reversed(lines[-80:]):
        text = line.strip()
        for keyword, marker in _STATUS_KEYWORDS:
            if keyword in line:
                return marker, text
    if lines:
        return state, lines[-1].strip()
    return state, detail


class MentoHust:
    def __init__(
        self,
        program: str,
        username: str,
        password: str,
        nic: str,
        extra_args: list[str] | None = None,
        log_path: str | os.PathLike[str] = "mentohust.log",
    ) -> None:
        self.program = program
        self.username = username
        self.password = password
        self.nic = nic
        self.extra_args = list(extra_args or [])
        self.log_path = Path(log_path)
        self._proc: subprocess.Popen | None = None

    def build_args(self) -> list[str]:
        # extra_args 来自配置（固定开关，不含账号密码）；账号/网卡/密码在此补入
        return [
            *self.extra_args,
            "-n", self.nic,
            "-u", self.username,
            "-p", self.password,
        ]

    def start(self) -> int:
        if self.is_running():
            return self._proc.pid  # type: ignore[union-attr]
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        logf = open(self.log_path, "w")
        kwargs: dict[str, Any] = {
            "stdout": logf,
            "stderr": subprocess.STDOUT,
            "cwd": str(self.log_path.parent),
        }
        # os.setsid 仅 Unix 提供；Windows 不传入进程组前置动作
        if hasattr(os, "setsid"):
            kwargs["preexec_fn"] = os.setsid
        self._proc = subprocess.Popen(
            [self.program, *self.build_args()],
            **kwargs,
        )
        return self._proc.pid

    def is_running(self) -> bool:
        if self._proc is None:
            return False
        if self._proc.poll() is None:
            return True
        self._proc = None
        return False

    def stop(self) -> None:
        if self._proc is None:
            return
        self._proc.terminate()
        try:
            self._proc.wait(timeout=3)
        except subprocess.TimeoutExpired:
            self._proc.kill()
            self._proc.wait()
        self._proc = None
        self._cleanup_locks()

    def _cleanup_locks(self) -> None:
        """清理 mentohust 可能残留的空 pid/锁文件（板子实测 pid 文件为 0 字节）。"""
        tmp = Path("/tmp")
        if not tmp.is_dir():
            return
        for item in tmp.iterdir():
            if "mentohust" in item.name and item.suffix in (".lock", ".pid"):
                try:
                    item.unlink()
                except OSError:
                    pass

    def tail_log(self, n: int = 80) -> list[str]:
        try:
            raw = self.log_path.read_bytes()
        except OSError:
            return []
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            # 真实 mentohust 日志为 GBK/GB18030
            text = raw.decode("gb18030", errors="replace")
        lines = text.replace("\r", "").strip().split("\n")
        return lines[-n:]

    def status(self) -> dict[str, str]:
        lines = self.tail_log()
        state, detail = classify(lines)
        if not self.is_running() and state not in ("success", "online"):
            state = "idle"
        return {"state": state, "detail": detail}
