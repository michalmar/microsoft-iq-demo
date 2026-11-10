"""Thin Fabric REST client (read/write) with LRO polling; HTTP and token are injectable for tests.

Tokens come from the demo az profile (``az account get-access-token``) only after the target
tenant/subscription was verified by the caller.
"""
from __future__ import annotations

import json
import subprocess
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from miq_demo.config import TENANT_ID, az_env

API = "https://api.fabric.microsoft.com/v1"
FABRIC_RESOURCE = "https://api.fabric.microsoft.com"
STORAGE_RESOURCE = "https://storage.azure.com"


class FabricError(RuntimeError):
    def __init__(self, status: int, method: str, url: str, body: str):
        self.status, self.body = status, body
        super().__init__(f"{method} {url} -> HTTP {status}: {body[:600]}")


@dataclass
class Response:
    status: int
    body: Any = None
    headers: dict[str, str] = field(default_factory=dict)


Http = Callable[[str, str, dict[str, str], bytes | None], Response]


def az_token(resource: str, config_dir: str | None = None) -> str:
    return subprocess.run(
        ["az", "account", "get-access-token", "--resource", resource, "--tenant", TENANT_ID,
         "--query", "accessToken", "-o", "tsv"],
        check=True, capture_output=True, text=True, env=az_env(config_dir),
    ).stdout.strip()


def urllib_http(method: str, url: str, headers: dict[str, str], data: bytes | None) -> Response:
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            raw = r.read()
            status, hdrs = r.status, {k.lower(): v for k, v in r.headers.items()}
    except urllib.error.HTTPError as e:
        raw, status, hdrs = e.read(), e.code, {k.lower(): v for k, v in e.headers.items()}
    text = raw.decode("utf-8", "replace")
    try:
        body = json.loads(text) if text else None
    except ValueError:
        body = text
    return Response(status, body, hdrs)


class FabricClient:
    def __init__(self, token: Callable[[str], str], http: Http = urllib_http,
                 sleep: Callable[[float], None] = time.sleep, lro_timeout: float = 600):
        self._token, self._http, self._sleep, self._lro_timeout = token, http, sleep, lro_timeout

    def raw(self, method: str, url: str, body: Any = None, resource: str = FABRIC_RESOURCE,
            headers: dict[str, str] | None = None, data: bytes | None = None) -> Response:
        h = {"Authorization": f"Bearer {self._token(resource)}", **(headers or {})}
        if body is not None:
            data, h["Content-Type"] = json.dumps(body).encode(), "application/json"
        for attempt in range(5):
            try:
                r = self._http(method, url, h, data)
            except OSError:  # transient connection errors (seen as ECONNREFUSED from the local network path)
                if attempt == 4:
                    raise
                self._sleep(2 ** attempt)
                continue
            if r.status != 429:
                return r
            self._sleep(float(r.headers.get("retry-after", 2 ** attempt)))
        return r

    def request(self, method: str, path: str, body: Any = None, ok: tuple[int, ...] = (200, 201, 202, 204)) -> Any:
        url = path if path.startswith("http") else f"{API}{path}"
        r = self.raw(method, url, body)
        if r.status not in ok:
            raise FabricError(r.status, method, url, json.dumps(r.body) if not isinstance(r.body, str) else r.body)
        if r.status == 202:
            return self._poll(r)
        return r.body

    def _poll(self, r: Response) -> Any:
        loc = r.headers.get("location")
        if not loc:
            return r.body
        deadline = time.monotonic() + self._lro_timeout
        wait = float(r.headers.get("retry-after", 2))
        while True:
            self._sleep(wait)
            op = self.raw("GET", loc)
            if op.status == 200 and isinstance(op.body, dict) and "status" in op.body:
                st = op.body["status"]
                if st == "Succeeded":
                    try:
                        res = self.raw("GET", f"{loc.rstrip('/')}/result")
                    except OSError:  # operations without a result resource (e.g. table load)
                        return op.body
                    return res.body if res.status == 200 else op.body
                if st in ("Failed", "Cancelled"):
                    raise FabricError(200, "LRO", loc, json.dumps(op.body))
            elif op.status == 200:
                return op.body
            elif op.status != 202:
                raise FabricError(op.status, "GET", loc, json.dumps(op.body))
            if time.monotonic() > deadline:
                raise FabricError(408, "LRO", loc, "operation did not finish in time")
            wait = float(op.headers.get("retry-after", 3))

    def get(self, path: str) -> Any:
        return self.request("GET", path)

    def list(self, path: str, key: str = "value") -> list[dict]:
        items: list[dict] = []
        url: str | None = path
        while url:
            body = self.request("GET", url)
            items += body.get(key, [])
            url = body.get("continuationUri")
        return items

    def post(self, path: str, body: Any = None) -> Any:
        return self.request("POST", path, body)
