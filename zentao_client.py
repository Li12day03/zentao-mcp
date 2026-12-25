from __future__ import annotations

import os
import re
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import httpx
from dotenv import dotenv_values, load_dotenv

ROOT_DIR = Path(__file__).resolve().parent
PLACEHOLDERS = {
    "http://你的禅道地址",
    "https://你的禅道地址",
    "你的账号",
    "你的密码",
}
HEADER_ACCOUNT = "X-Zentao-Account"
HEADER_PASSWORD = "X-Zentao-Password"
HEADER_URL = "X-Zentao-Url"
HEADER_PRODUCT_ID = "X-Zentao-Product-Id"
HEADER_RESOLVE_COMMENT = "X-Zentao-Resolve-Comment"
HEADER_AUTO_RESOLVE_BUG = "X-Zentao-Auto-Resolve-Bug"


def _usable(value: str) -> bool:
    return bool(value) and value not in PLACEHOLDERS


def _read_value(name: str, file_values: dict[str, str | None], default: str = "") -> str:
    env_value = os.getenv(name, "").strip()
    file_value = str(file_values.get(name) or "").strip()
    for value in (env_value, file_value):
        if _usable(value):
            return value
    return env_value or file_value or default


def _header(headers: Mapping[str, str], name: str) -> str:
    return str(headers.get(name) or "").strip()


def load_config(
    account: str = "",
    password: str = "",
    url: str = "",
    product_id: str = "",
    resolve_comment: str = "",
    auto_resolve_bug: str = "",
) -> dict[str, str]:
    load_dotenv(ROOT_DIR / ".env", override=False)
    file_values = dotenv_values(ROOT_DIR / ".env")
    config = {
        "url": _read_value("ZENTAO_URL", file_values),
        "account": account.strip(),
        "password": password.strip(),
        "resolve_comment": _read_value("ZENTAO_RESOLVE_COMMENT", file_values, "false"),
        "auto_resolve_bug": _read_value("ZENTAO_AUTO_RESOLVE_BUG", file_values, "false"),
        "product_id": _read_value("ZENTAO_PRODUCT_ID", file_values, "15"),
        "host": _read_value("ZENTAO_MCP_HOST", file_values, "0.0.0.0"),
        "port": _read_value("ZENTAO_MCP_PORT", file_values, "8000"),
    }
    if _usable(url.strip()):
        config["url"] = url.strip()
    if _usable(product_id.strip()):
        config["product_id"] = product_id.strip()
    if resolve_comment.strip():
        config["resolve_comment"] = resolve_comment.strip()
    if auto_resolve_bug.strip():
        config["auto_resolve_bug"] = auto_resolve_bug.strip()
    return config


def client_from_headers(headers: Mapping[str, str] | None) -> "ZentaoClient":
    headers = headers or {}
    account = _header(headers, "x-zentao-account")
    password = _header(headers, "x-zentao-password")
    if not _usable(account) or not _usable(password):
        raise RuntimeError(f"请在 MCP headers 中填写 {HEADER_ACCOUNT} 和 {HEADER_PASSWORD}")
    return ZentaoClient(
        account=account,
        password=password,
        url=_header(headers, "x-zentao-url"),
        product_id=_header(headers, "x-zentao-product-id"),
        resolve_comment=_header(headers, "x-zentao-resolve-comment"),
        auto_resolve_bug=_header(headers, "x-zentao-auto-resolve-bug"),
    )


def normalize_url(url: str) -> str:
    url = url.rstrip("/")
    for suffix in ("/api.php/v1", "/api.php"):
        if url.endswith(suffix):
            url = url[: -len(suffix)]
    return url.rstrip("/")


def missing_config(config: dict[str, str]) -> list[str]:
    missing: list[str] = []
    mapping = {
        "url": "ZENTAO_URL",
        "account": HEADER_ACCOUNT,
        "password": HEADER_PASSWORD,
    }
    for key, env_name in mapping.items():
        value = config[key]
        if not value or value in PLACEHOLDERS:
            missing.append(env_name)
    return missing


def resolve_comment(reason: str, solution: str, enabled: bool) -> str:
    if not enabled:
        return ""
    return f"原因：{reason}\n解决方法：{solution}"


def html_to_text(html: str) -> str:
    text = re.sub(r"<br\s*/?>", "\n", html or "", flags=re.I)
    text = re.sub(r"</p>", "\n", text, flags=re.I)
    text = re.sub(r"<[^>]+>", "", text)
    return re.sub(r"\n{2,}", "\n", text).strip()


def _parse_json(response: httpx.Response) -> Any:
    try:
        return response.json()
    except ValueError:
        return None


def _safe_response(data: Any, text: str) -> Any:
    if isinstance(data, dict):
        return {key: value for key, value in data.items() if key != "token"}
    snippet = text.strip().replace("\n", " ")
    return snippet[:300]


def _account_of(value: Any) -> str:
    if isinstance(value, dict):
        return str(value.get("account") or "")
    return str(value or "")


def _realname_of(value: Any) -> str:
    if isinstance(value, dict):
        return str(value.get("realname") or value.get("account") or "")
    return str(value or "")


class ZentaoClient:
    def __init__(
        self,
        account: str,
        password: str,
        url: str = "",
        product_id: str = "",
        resolve_comment: str = "",
        auto_resolve_bug: str = "",
    ) -> None:
        self.config = load_config(
            account=account,
            password=password,
            url=url,
            product_id=product_id,
            resolve_comment=resolve_comment,
            auto_resolve_bug=auto_resolve_bug,
        )
        missing = missing_config(self.config)
        if missing:
            raise RuntimeError("请先填写禅道配置: " + ", ".join(missing))
        self.base_url = normalize_url(self.config["url"])
        self.token = ""

    def _headers(self) -> dict[str, str]:
        headers = {"Content-Type": "application/json"}
        if self.token:
            headers["Token"] = self.token
        return headers

    def login(self) -> str:
        with httpx.Client(timeout=15.0, follow_redirects=True) as client:
            resp = client.post(
                f"{self.base_url}/api.php/v1/tokens",
                json={"account": self.config["account"], "password": self.config["password"]},
                headers={"Content-Type": "application/json"},
            )
            data = _parse_json(resp)
            token = data.get("token") if isinstance(data, dict) else None
            if resp.status_code >= 400 or not token:
                raise RuntimeError(f"禅道登录失败: {_safe_response(data, resp.text)}")
            self.token = token
            return token

    def request(self, method: str, path: str, **kwargs: Any) -> Any:
        if not self.token:
            self.login()
        with httpx.Client(timeout=20.0, follow_redirects=True) as client:
            resp = client.request(
                method,
                f"{self.base_url}{path}",
                headers=self._headers(),
                **kwargs,
            )
            data = _parse_json(resp)
            if resp.status_code >= 400:
                raise RuntimeError(f"禅道接口失败 {resp.status_code}: {_safe_response(data, resp.text)}")
            return data

    def get_bug(self, bug_id: int) -> dict[str, Any]:
        data = self.request("GET", f"/api.php/v1/bugs/{bug_id}")
        if not isinstance(data, dict) or not data.get("id"):
            raise RuntimeError(f"未找到 Bug {bug_id}")
        data["steps_text"] = html_to_text(str(data.get("steps") or ""))
        return data

    def get_my_bugs(self, status: str = "active") -> list[dict[str, Any]]:
        product_id = self.config["product_id"]
        account = self.config["account"]
        page = 1
        mine: list[dict[str, Any]] = []
        while True:
            data = self.request(
                "GET",
                f"/api.php/v1/products/{product_id}/bugs",
                params={"limit": 100, "page": page, "status": "unclosed"},
            )
            bugs = data.get("bugs") or []
            total = int(data.get("total") or 0)
            for bug in bugs:
                if _account_of(bug.get("assignedTo")) != account:
                    continue
                if status and bug.get("status") != status:
                    continue
                mine.append(
                    {
                        "id": bug.get("id"),
                        "title": bug.get("title"),
                        "status": bug.get("status"),
                        "pri": bug.get("pri"),
                        "severity": bug.get("severity"),
                        "assigned_to": _realname_of(bug.get("assignedTo")),
                    }
                )
            if page * 100 >= total or not bugs:
                break
            page += 1
        mine.sort(key=lambda item: int(item["id"]), reverse=True)
        return mine

    def resolve_bug(
        self,
        bug_id: int,
        comment: str = "",
        resolution: str = "fixed",
        resolved_build: str = "trunk",
        reason: str = "",
        solution: str = "",
    ) -> dict[str, Any]:
        before = self.get_bug(bug_id)
        if before.get("status") != "active":
            raise RuntimeError(f"Bug {bug_id} 当前状态是 {before.get('status')}，不能标记已解决")
        note = resolve_comment(reason, solution, self.config["resolve_comment"].lower() == "true")
        if not note:
            note = comment if self.config["resolve_comment"].lower() == "true" else ""
        self.request(
            "POST",
            f"/api.php/v1/bugs/{bug_id}/resolve",
            json={
                "resolution": resolution,
                "resolvedBuild": resolved_build,
                "comment": note,
            },
        )
        after = self.get_bug(bug_id)
        if after.get("status") != "resolved":
            raise RuntimeError(f"Bug {bug_id} 解决后状态仍是 {after.get('status')}")
        return {
            "ok": True,
            "bug_id": bug_id,
            "title": after.get("title"),
            "before_status": before.get("status"),
            "after_status": after.get("status"),
            "resolution": after.get("resolution"),
            "comment": note,
        }


def check_connection(account: str, password: str) -> dict[str, Any]:
    config = load_config(account=account, password=password)
    missing = missing_config(config)
    if missing:
        return {
            "ok": False,
            "step": "config",
            "message": "请先填写禅道配置: " + ", ".join(missing),
            "missing": missing,
        }

    base_url = normalize_url(config["url"])
    token_url = f"{base_url}/api.php/v1/tokens"
    user_url = f"{base_url}/api.php/v1/user"

    try:
        with httpx.Client(timeout=15.0, follow_redirects=True) as client:
            token_resp = client.post(
                token_url,
                json={"account": config["account"], "password": config["password"]},
                headers={"Content-Type": "application/json"},
            )
            token_data = _parse_json(token_resp)
            token = token_data.get("token") if isinstance(token_data, dict) else None
            if token_resp.status_code >= 400 or not token:
                return {
                    "ok": False,
                    "step": "login",
                    "message": "禅道登录失败，请检查地址、账号、密码，以及 REST API 是否可用",
                    "url": token_url,
                    "status_code": token_resp.status_code,
                    "response": _safe_response(token_data, token_resp.text),
                }

            user_resp = client.get(
                user_url,
                headers={"Token": token, "Content-Type": "application/json"},
            )
            user_data = _parse_json(user_resp)
            profile = user_data.get("profile") if isinstance(user_data, dict) else None
            if user_resp.status_code >= 400 or not isinstance(profile, dict):
                return {
                    "ok": False,
                    "step": "profile",
                    "message": "已拿到 Token，但读取当前用户信息失败",
                    "url": user_url,
                    "status_code": user_resp.status_code,
                    "response": _safe_response(user_data, user_resp.text),
                }

            return {
                "ok": True,
                "step": "done",
                "message": "禅道连接成功",
                "url": base_url,
                "account": profile.get("account") or config["account"],
                "realname": profile.get("realname") or "",
                "admin": bool(profile.get("admin")),
            }
    except httpx.RequestError as exc:
        return {
            "ok": False,
            "step": "network",
            "message": f"无法访问禅道地址: {exc}",
            "url": base_url,
        }
