"""Async Cloudflare API client and tunnel route logic."""

from __future__ import annotations

import asyncio
import copy
import re
from typing import Any

import aiohttp

from .const import API_BASE

AUTH_ERROR_CODES = {9103, 9106, 9109, 10000, 10001}

HOST_RE = re.compile(r"^(\*\.)?([a-z0-9]([a-z0-9-]*[a-z0-9])?\.)+[a-z][a-z0-9-]{1,62}$", re.I)
SERVICE_RE = re.compile(
    r"^((https?|ssh|tcp|rdp|smb|unix|unix\+tls|socks5?)://\S+|http_status:\d{3}|hello_world|bastion)$", re.I
)
# service field name -> Cloudflare originRequest key
ORIGIN_KEYS = {
    "no_tls_verify": "noTLSVerify",
    "http_host_header": "httpHostHeader",
    "origin_server_name": "originServerName",
}


class CloudflareError(Exception):
    """Generic API error. `key` maps to a translation key in `exceptions`."""

    def __init__(self, message: str, *, key: str = "api_error", placeholders: dict[str, str] | None = None) -> None:
        super().__init__(message)
        self.key = key
        self.placeholders = placeholders if placeholders is not None else {"message": message}


class CloudflareAuthError(CloudflareError):
    """Token invalid or lacking permissions."""

    def __init__(self, message: str) -> None:
        super().__init__(message, key="auth_failed")


class RouteError(CloudflareError):
    """Invalid user input / route state (maps to ServiceValidationError)."""


# --------------------------------------------------------------------------- helpers

def _norm(value: Any) -> str | None:
    if value is None:
        return None
    value = str(value).strip()
    return value or None


def is_catch_all(rule: dict) -> bool:
    return "hostname" not in rule and "path" not in rule


def find_rule(ingress: list[dict], hostname: str | None, path: str | None) -> int | None:
    host = (_norm(hostname) or "").lower()
    for i, rule in enumerate(ingress):
        if (rule.get("hostname") or "").lower() == host and _norm(rule.get("path")) == _norm(path):
            return i
    return None


def host_in_use(ingress: list[dict], hostname: str) -> bool:
    return any((r.get("hostname") or "").lower() == hostname.lower() for r in ingress)


def validate_hostname(hostname: str | None) -> str:
    host = (_norm(hostname) or "").lower()
    if not HOST_RE.match(host):
        raise RouteError(f"Invalid hostname: {hostname}", key="invalid_hostname", placeholders={"hostname": str(hostname)})
    return host


def validate_service(service: str | None) -> str:
    svc = _norm(service) or ""
    if not SERVICE_RE.match(svc):
        raise RouteError(f"Invalid service: {service}", key="invalid_service", placeholders={"service": str(service)})
    return svc


def rule_to_route(rule: dict) -> dict:
    """Ingress rule -> flat dict exposed to Home Assistant."""
    origin = rule.get("originRequest") or {}
    return {
        "hostname": rule.get("hostname"),
        "path": rule.get("path"),
        "service": rule.get("service"),
        "no_tls_verify": bool(origin.get("noTLSVerify")),
        "http_host_header": origin.get("httpHostHeader"),
        "origin_server_name": origin.get("originServerName"),
        "origin_request": origin,
    }


def _apply_origin(rule: dict, values: dict) -> None:
    origin = dict(rule.get("originRequest") or {})
    for field, cf_key in ORIGIN_KEYS.items():
        if field not in values:
            continue
        val = values[field]
        if field == "no_tls_verify":
            if val:
                origin[cf_key] = True
            else:
                origin.pop(cf_key, None)
        elif _norm(val):
            origin[cf_key] = _norm(val)
        else:
            origin.pop(cf_key, None)
    if origin:
        rule["originRequest"] = origin
    else:
        rule.pop("originRequest", None)


def _ensure_catch_all(ingress: list[dict]) -> None:
    if not ingress or not is_catch_all(ingress[-1]):
        ingress.append({"service": "http_status:404"})


# --------------------------------------------------------------------------- api

class CloudflareApi:
    """Minimal Cloudflare v4 client for tunnels and DNS."""

    def __init__(self, session: aiohttp.ClientSession, token: str) -> None:
        self._session = session
        self._token = token

    async def request(self, method: str, path: str, *, json: Any = None, params: dict | None = None) -> dict:
        try:
            async with self._session.request(
                method,
                API_BASE + path,
                json=json,
                params=params,
                headers={"Authorization": f"Bearer {self._token}"},
                timeout=aiohttp.ClientTimeout(total=30),
            ) as resp:
                status = resp.status
                try:
                    payload = await resp.json(content_type=None)
                except ValueError:
                    payload = None
        except (aiohttp.ClientError, asyncio.TimeoutError) as err:
            raise CloudflareError(f"Connection to Cloudflare failed: {err}") from err

        if not isinstance(payload, dict):
            raise CloudflareError(f"HTTP {status} for {method} {path}")
        if not payload.get("success"):
            errors = payload.get("errors") or []
            msg = "; ".join(f"[{e.get('code')}] {e.get('message')}" for e in errors) or f"HTTP {status}"
            if status == 401 or any(e.get("code") in AUTH_ERROR_CODES for e in errors):
                raise CloudflareAuthError(msg)
            raise CloudflareError(msg)
        return payload

    async def paged(self, path: str, params: dict | None = None) -> list[dict]:
        params = {**(params or {}), "per_page": 50, "page": 1}
        out: list[dict] = []
        while True:
            payload = await self.request("GET", path, params=params)
            out += payload.get("result") or []
            info = payload.get("result_info") or {}
            if params["page"] >= (info.get("total_pages") or 1):
                return out
            params["page"] += 1

    # accounts / tunnels -----------------------------------------------------
    async def list_accounts(self) -> list[dict]:
        """/accounts is often empty for restricted tokens -> derive from zones."""
        accounts = {a["id"]: a.get("name") or a["id"] for a in await self.paged("/accounts")}
        if not accounts:
            try:
                for zone in await self.paged("/zones"):
                    acc = zone.get("account") or {}
                    if acc.get("id"):
                        accounts.setdefault(acc["id"], acc.get("name") or acc["id"])
            except CloudflareAuthError:
                raise
            except CloudflareError:
                pass
        return [{"id": k, "name": v} for k, v in accounts.items()]

    async def list_tunnels(self, account_id: str) -> list[dict]:
        tunnels = await self.paged(f"/accounts/{account_id}/cfd_tunnel", {"is_deleted": "false"})
        return sorted(tunnels, key=lambda t: (t.get("name") or "").lower())

    async def get_config(self, account_id: str, tunnel_id: str) -> dict:
        res = (await self.request("GET", f"/accounts/{account_id}/cfd_tunnel/{tunnel_id}/configurations"))["result"]
        config = (res or {}).get("config") or {}
        config.setdefault("ingress", [{"service": "http_status:404"}])
        return config

    async def put_config(self, account_id: str, tunnel_id: str, config: dict) -> None:
        await self.request("PUT", f"/accounts/{account_id}/cfd_tunnel/{tunnel_id}/configurations", json={"config": config})

    # dns ---------------------------------------------------------------------
    async def zone_for(self, hostname: str) -> dict:
        zones = await self.paged("/zones")
        matches = [z for z in zones if hostname == z["name"] or hostname.endswith("." + z["name"])]
        if not matches:
            raise RouteError(f"No zone found for {hostname}", key="zone_not_found", placeholders={"hostname": hostname})
        return max(matches, key=lambda z: len(z["name"]))

    async def ensure_dns(self, hostname: str, tunnel_id: str, overwrite: bool) -> list[str]:
        target = f"{tunnel_id}.cfargotunnel.com"
        zone = await self.zone_for(hostname)
        base = f"/zones/{zone['id']}/dns_records"
        records = (await self.request("GET", base, params={"name": hostname}))["result"]
        body = {"type": "CNAME", "name": hostname, "content": target, "proxied": True, "comment": "managed by xCloudy"}
        if not records:
            await self.request("POST", base, json=body)
            return [f"DNS: CNAME {hostname} -> {target} created"]
        rec = records[0]
        if rec["type"] == "CNAME" and rec["content"] == target:
            return [f"DNS: {hostname} already points to the tunnel"]
        if not overwrite:
            raise RouteError(
                f"DNS record {hostname} already exists ({rec['type']} -> {rec['content']})",
                key="dns_conflict",
                placeholders={"hostname": hostname, "target": f"{rec['type']} {rec['content']}"},
            )
        for extra in records[1:]:
            await self.request("DELETE", f"{base}/{extra['id']}")
        if rec["type"] == "CNAME":
            await self.request("PUT", f"{base}/{rec['id']}", json=body)
        else:
            await self.request("DELETE", f"{base}/{rec['id']}")
            await self.request("POST", base, json=body)
        return [f"DNS: {hostname} now points to the tunnel (was {rec['type']} -> {rec['content']})"]

    async def remove_dns(self, hostname: str, tunnel_id: str) -> list[str]:
        target = f"{tunnel_id}.cfargotunnel.com"
        zone = await self.zone_for(hostname)
        base = f"/zones/{zone['id']}/dns_records"
        for rec in (await self.request("GET", base, params={"name": hostname}))["result"]:
            if rec["type"] == "CNAME" and rec["content"] == target:
                await self.request("DELETE", f"{base}/{rec['id']}")
                return [f"DNS: CNAME {hostname} deleted"]
        return [f"DNS: no tunnel CNAME for {hostname}, nothing deleted"]


# --------------------------------------------------------------------------- routes

class RouteManager:
    """Read-modify-write operations on a tunnel's ingress, serialised per tunnel."""

    def __init__(self, api: CloudflareApi, account_id: str) -> None:
        self.api = api
        self.account_id = account_id
        self._locks: dict[str, asyncio.Lock] = {}

    def _lock(self, tunnel_id: str) -> asyncio.Lock:
        return self._locks.setdefault(tunnel_id, asyncio.Lock())

    async def add(
        self, tunnel_id: str, data: dict, *, manage_dns: bool = True, overwrite_dns: bool = False
    ) -> tuple[list[dict], list[str]]:
        hostname = validate_hostname(data.get("hostname"))
        service = validate_service(data.get("service"))
        path = _norm(data.get("path"))
        rule: dict = {"hostname": hostname, "service": service}
        if path:
            rule["path"] = path
        _apply_origin(rule, data)

        async with self._lock(tunnel_id):
            config = await self.api.get_config(self.account_id, tunnel_id)
            ingress = config["ingress"]
            if find_rule(ingress, hostname, path) is not None:
                raise RouteError("Route exists", key="route_exists", placeholders={"hostname": hostname})
            log: list[str] = []
            if manage_dns:
                log += await self.api.ensure_dns(hostname, tunnel_id, overwrite_dns)
            pos = len(ingress) - 1 if ingress and is_catch_all(ingress[-1]) else len(ingress)
            ingress.insert(pos, rule)
            _ensure_catch_all(ingress)
            await self.api.put_config(self.account_id, tunnel_id, config)
        return ingress, [f"Route {hostname} -> {service} created", *log]

    async def update(
        self, tunnel_id: str, hostname: str, path: str | None, changes: dict,
        *, manage_dns: bool = True, overwrite_dns: bool = False,
    ) -> tuple[list[dict], list[str]]:
        async with self._lock(tunnel_id):
            config = await self.api.get_config(self.account_id, tunnel_id)
            ingress = config["ingress"]
            idx = find_rule(ingress, hostname, path)
            if idx is None:
                raise RouteError("Route not found", key="route_not_found", placeholders={"hostname": str(hostname)})
            old = ingress[idx]
            new = copy.deepcopy(old)
            if _norm(changes.get("new_hostname")):
                new["hostname"] = validate_hostname(changes["new_hostname"])
            if "new_path" in changes:
                if _norm(changes["new_path"]):
                    new["path"] = _norm(changes["new_path"])
                else:
                    new.pop("path", None)
            if _norm(changes.get("service")):
                new["service"] = validate_service(changes["service"])
            _apply_origin(new, changes)

            dup = find_rule(ingress, new["hostname"], new.get("path"))
            if dup is not None and dup != idx:
                raise RouteError("Route exists", key="route_exists", placeholders={"hostname": new["hostname"]})

            log: list[str] = []
            host_changed = new["hostname"] != old.get("hostname")
            if manage_dns and host_changed:
                log += await self.api.ensure_dns(new["hostname"], tunnel_id, overwrite_dns)
            ingress[idx] = new
            await self.api.put_config(self.account_id, tunnel_id, config)
            if manage_dns and host_changed and old.get("hostname") and not host_in_use(ingress, old["hostname"]):
                log += await self.api.remove_dns(old["hostname"], tunnel_id)
        return ingress, [f"Route {new['hostname']} -> {new['service']} updated", *log]

    async def delete(
        self, tunnel_id: str, hostname: str, path: str | None, *, keep_dns: bool = False
    ) -> tuple[list[dict], list[str]]:
        async with self._lock(tunnel_id):
            config = await self.api.get_config(self.account_id, tunnel_id)
            ingress = config["ingress"]
            idx = find_rule(ingress, hostname, path)
            if idx is None:
                raise RouteError("Route not found", key="route_not_found", placeholders={"hostname": str(hostname)})
            removed = ingress.pop(idx)
            await self.api.put_config(self.account_id, tunnel_id, config)
            log = [f"Route {removed['hostname']} deleted"]
            if not keep_dns and not host_in_use(ingress, removed["hostname"]):
                log += await self.api.remove_dns(removed["hostname"], tunnel_id)
        return ingress, log

    async def move(self, tunnel_id: str, hostname: str, path: str | None, direction: str) -> tuple[list[dict], list[str]]:
        async with self._lock(tunnel_id):
            config = await self.api.get_config(self.account_id, tunnel_id)
            ingress = config["ingress"]
            idx = find_rule(ingress, hostname, path)
            if idx is None:
                raise RouteError("Route not found", key="route_not_found", placeholders={"hostname": str(hostname)})
            target = idx - 1 if direction == "up" else idx + 1
            last = len(ingress) - 1 if is_catch_all(ingress[-1]) else len(ingress)
            if 0 <= target < last:
                ingress[idx], ingress[target] = ingress[target], ingress[idx]
                await self.api.put_config(self.account_id, tunnel_id, config)
        return ingress, [f"Route {hostname} moved {direction}"]
