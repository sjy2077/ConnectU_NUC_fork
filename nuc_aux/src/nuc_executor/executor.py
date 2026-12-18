"""二级执行器入口：接收 ConnectU 外部驱动请求，调用 mentohust 完成认证。

请求来自 ConnectU `drivers/external/driver.py` 的 `build_request`，结构：
{
  "schema": 1,
  "school_id": "...",
  "school_name": "...",
  "protocol": "ruijie-l2",
  "program": "mentohust",
  "arguments": [...固定开关...],
  "username": "...",
  "options": {...}
}

凭据规则：
- 账号取自 `username`；
- 密码只从环境变量 `CONNECTU_PASSWORD` 读取，不进命令行、配置、日志、回显；
- 网卡名取 payload 扩展字段 `nic` / `options.nic` / 环境 `CONNECTU_NIC`，默认 eth0。

用法：
    echo '<payload-json>' | CONNECTU_PASSWORD=*** python -m nuc_executor
    echo '<payload-json>' | CONNECTU_PASSWORD=*** python -m nuc_executor --watch
"""

from __future__ import annotations

import json
import os
import sys
import time
from typing import Any

from .mentohust import MentoHust

DEFAULT_NIC = "eth0"
DEFAULT_WAIT_SECONDS = 10
POLL_INTERVAL = 1.0


def _pick_nic(payload: dict[str, Any]) -> str:
    options = payload.get("options") or {}
    return (
        payload.get("nic")
        or options.get("nic")
        or os.environ.get("CONNECTU_NIC")
        or DEFAULT_NIC
    )


def _read_payload() -> dict[str, Any]:
    raw = sys.stdin.read()
    if not raw.strip():
        raise SystemExit("未收到请求 payload（stdin 为空）")
    return json.loads(raw)


def run_once(payload: dict[str, Any], watch: bool) -> dict[str, Any]:
    password = os.environ.get("CONNECTU_PASSWORD", "")
    if not password:
        raise SystemExit("缺少环境变量 CONNECTU_PASSWORD（密码不接受命令行/配置传入）")

    program = payload.get("program") or "mentohust"
    arguments = list(payload.get("arguments") or [])
    username = payload.get("username") or ""
    nic = _pick_nic(payload)
    options = payload.get("options") or {}
    wait_seconds = float(options.get("wait_seconds", DEFAULT_WAIT_SECONDS))

    client = MentoHust(
        program=program,
        username=username,
        password=password,
        nic=nic,
        extra_args=arguments,
    )
    result: dict[str, Any] = {
        "success": False,
        "message": "",
        "school_id": payload.get("school_id"),
        "school_name": payload.get("school_name"),
        "protocol": payload.get("protocol"),
        "pid": None,
    }

    try:
        result["pid"] = client.start()
    except OSError as exc:
        result.update(state="error", detail=str(exc),
                      message=f"外部程序启动失败：{program}")
        return result

    deadline = time.monotonic() + wait_seconds

    while time.monotonic() < deadline:
        status = client.status()
        state = status["state"]
        if state in ("success", "online"):
            result.update(success=True, message="认证成功", state=state,
                          detail=status["detail"])
            break
        if state in ("fail", "error"):
            result.update(success=False, message="认证失败", state=state,
                          detail=status["detail"])
            break
        time.sleep(POLL_INTERVAL)
    else:
        status = client.status()
        result.update(state=status["state"], detail=status["detail"],
                      message="等待判定超时，状态见 state 字段")

    if watch:
        # 常驻看护：掉线/进程退出后重新拉起（对照板子 rj-watch.sh）
        while True:
            time.sleep(15)
            if not client.is_running():
                try:
                    client.start()
                except OSError:
                    pass

    client.stop()
    return result


def main() -> int:
    payload = _read_payload()
    watch = "--watch" in sys.argv
    result = run_once(payload, watch=watch)
    sys.stdout.write(json.dumps(result, ensure_ascii=False) + "\n")
    return 0 if result.get("success") else 2


if __name__ == "__main__":
    raise SystemExit(main())
