from __future__ import annotations

import socket
import sys

from mcp.server import MCPServer
from mcp.server.mcpserver import Context

from bug_flow import show_confirm
from zentao_client import ZentaoClient, check_connection, client_from_headers, load_config

mcp = MCPServer("zentao")


def _client(ctx: Context) -> ZentaoClient:
    return client_from_headers(ctx.headers)


@mcp.tool()
def check_zentao_connection(ctx: Context) -> dict:
    """检查当前配置能否登录禅道，并返回当前用户信息。"""
    try:
        client = _client(ctx)
    except RuntimeError as exc:
        return {"ok": False, "step": "config", "message": str(exc)}
    return check_connection(account=client.config["account"], password=client.config["password"])


@mcp.tool()
def get_my_bugs(ctx: Context, status: str = "active") -> dict:
    """获取当前账号被指派的 Bug 列表。"""
    bugs = _client(ctx).get_my_bugs(status=status)
    return {"total": len(bugs), "bugs": bugs}


@mcp.tool()
def get_bug_detail(ctx: Context, bug_id: int) -> dict:
    """获取指定 Bug 的详情、步骤和当前状态。"""
    bug = _client(ctx).get_bug(bug_id)
    return {
        "id": bug.get("id"),
        "title": bug.get("title"),
        "status": bug.get("status"),
        "pri": bug.get("pri"),
        "severity": bug.get("severity"),
        "product": bug.get("productName"),
        "assigned_to": bug.get("assignedTo"),
        "opened_by": bug.get("openedBy"),
        "steps": bug.get("steps"),
        "steps_text": bug.get("steps_text"),
        "files": bug.get("files"),
        "actions": bug.get("actions"),
    }


@mcp.tool()
def show_fix_confirm(ctx: Context, bug_id: int, reason: str, solution: str) -> dict:
    """Bug 修改完成后，后台展示 BUG ID、标题、原因和解决方法。不回写禅道。"""
    client = _client(ctx)
    bug = client.get_bug(bug_id)
    message = show_confirm(bug_id, str(bug.get("title") or ""), reason, solution)
    return {
        "bug_id": bug_id,
        "title": bug.get("title"),
        "status": bug.get("status"),
        "reason": reason,
        "solution": solution,
        "message": message,
        "auto_resolve": client.config["auto_resolve_bug"].lower() == "true",
    }


@mcp.tool()
def resolve_bug(
    ctx: Context,
    bug_id: int,
    reason: str = "",
    solution: str = "",
    comment: str = "",
    resolution: str = "fixed",
    resolved_build: str = "trunk",
) -> dict:
    """将指定 Bug 标记为已解决。默认需用户确认后才能调用；ZENTAO_AUTO_RESOLVE_BUG=true 时可在修改完成后自动调用。原因和解决方法是否写入备注，由 ZENTAO_RESOLVE_COMMENT 决定，默认不写入。"""
    return _client(ctx).resolve_bug(
        bug_id=bug_id,
        comment=comment,
        resolution=resolution,
        resolved_build=resolved_build,
        reason=reason,
        solution=solution,
    )


def _lan_ip() -> str:
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.connect(("1.1.1.1", 80))
        return sock.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        sock.close()


def _port_in_use(host: str, port: int) -> bool:
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        sock.bind((host, port))
    except OSError:
        return True
    finally:
        sock.close()
    return False


def _ok(message: str) -> None:
    print(f"\033[32m{message}\033[0m")


def main() -> None:
    config = load_config()
    if not config["url"] or config["url"] in {"http://你的禅道地址", "https://你的禅道地址"}:
        print("请先在 .env 填写 ZENTAO_URL", file=sys.stderr)
        raise SystemExit(1)

    host = config["host"] or "0.0.0.0"
    port = int(config["port"] or "8000")
    url = f"http://{_lan_ip()}:{port}/mcp"
    tip = "请在 mcp.json 里配置 url，并在 headers 填写禅道地址、账号、密码等配置"
    if _port_in_use(host, port):
        _ok(f"禅道 MCP 已在运行: {url}")
        _ok(tip)
        return
    _ok(f"禅道 MCP 已启动: {url}")
    _ok(tip)
    mcp.run(transport="streamable-http", host=host, port=port)


if __name__ == "__main__":
    main()
