#!/usr/bin/env python3
"""MEME6 AI 桥：把浏览器的跨域请求转给本机 Magpie 路由。

为什么要这一层：
  - Magpie 只对「Settings → Network and sharing → Web pages」里列出的网页
    放行，未登记的 Origin 直接 403，且不返回 CORS 头，浏览器读不到响应。
  - GitHub Pages 是 https 页面，直连 http://127.0.0.1 还需要私有网络预检。

这个桥只监听回环地址，只转发 /v1/*，并去掉 Origin 头，因此不会变成对外的
开放代理。默认端口 3435，Magpie 默认 3425。

用法：
    python3 meme6-ai-bridge.py [--port 3435] [--magpie http://127.0.0.1:3425]
"""

from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ALLOWED_PATHS = ("/v1/chat/completions", "/v1/models", "/v1/responses", "/v1/messages")
MAX_BODY = 2 * 1024 * 1024


def probe_magpie(base: str) -> tuple[bool, str]:
    try:
        req = urllib.request.Request(base + "/v1/models", method="GET")
        with urllib.request.urlopen(req, timeout=4) as r:
            data = json.loads(r.read() or b"{}")
        models = [m.get("id") for m in data.get("data", [])]
        return True, "%d models" % len(models)
    except Exception as exc:  # noqa: BLE001
        return False, str(exc)


class BridgeHandler(BaseHTTPRequestHandler):
    server_version = "meme6-ai-bridge/1.0"
    protocol_version = "HTTP/1.1"
    magpie_base = "http://127.0.0.1:3425"

    # ── helpers ────────────────────────────────────────────────
    def _cors(self) -> None:
        origin = self.headers.get("Origin", "*")
        self.send_header("Access-Control-Allow-Origin", origin)
        self.send_header("Vary", "Origin")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Authorization, Content-Type")
        self.send_header("Access-Control-Allow-Private-Network", "true")
        self.send_header("Access-Control-Max-Age", "600")

    def _json(self, status: int, payload: dict) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode()
        self.send_response(status)
        self._cors()
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format: str, *args) -> None:  # noqa: A002
        sys.stderr.write("[bridge] %s\n" % (format % args))

    # ── verbs ──────────────────────────────────────────────────
    def do_OPTIONS(self) -> None:  # noqa: N802
        self.send_response(204)
        self._cors()
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_GET(self) -> None:  # noqa: N802
        if self.path.split("?")[0] == "/health":
            ok, detail = probe_magpie(self.magpie_base)
            self._json(200 if ok else 502, {"bridge": True, "magpie": ok, "detail": detail})
            return
        if self.path.split("?")[0] in ALLOWED_PATHS:
            self._forward("GET", None)
            return
        self._json(404, {"error": {"message": "bridge only serves /health and /v1/*"}})

    def do_POST(self) -> None:  # noqa: N802
        if self.path.split("?")[0] not in ALLOWED_PATHS:
            self._json(404, {"error": {"message": "bridge only serves /v1/*"}})
            return
        length = int(self.headers.get("Content-Length") or 0)
        if length > MAX_BODY:
            self._json(413, {"error": {"message": "body too large"}})
            return
        self._forward("POST", self.rfile.read(length) if length else b"")

    # ── proxy ──────────────────────────────────────────────────
    def _forward(self, method: str, body: bytes | None) -> None:
        url = self.magpie_base + self.path
        headers = {"Content-Type": self.headers.get("Content-Type", "application/json")}
        auth = self.headers.get("Authorization")
        if auth:  # 只有用户自己填了网关密钥才带上去
            headers["Authorization"] = auth
        req = urllib.request.Request(url, data=body, method=method, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=180) as r:
                payload = r.read()
                ctype = r.headers.get("Content-Type", "application/json")
                status = r.status
        except urllib.error.HTTPError as exc:
            payload = exc.read()
            ctype = exc.headers.get("Content-Type", "application/json")
            status = exc.code
        except Exception as exc:  # noqa: BLE001
            self._json(502, {"error": {"message": "无法连接本机 Magpie（%s）。确认 Magpie 正在运行。" % exc}})
            return
        self.send_response(status)
        self._cors()
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)


def main() -> None:
    ap = argparse.ArgumentParser(description="MEME6 AI bridge → Magpie")
    ap.add_argument("--port", type=int, default=3435)
    ap.add_argument("--magpie", default="http://127.0.0.1:3425")
    args = ap.parse_args()

    BridgeHandler.magpie_base = args.magpie.rstrip("/")
    httpd = ThreadingHTTPServer(("127.0.0.1", args.port), BridgeHandler)
    ok, detail = probe_magpie(BridgeHandler.magpie_base)
    print(f"MEME6 AI 桥已启动：http://127.0.0.1:{args.port}/v1  →  {BridgeHandler.magpie_base}")
    print(f"Magpie 探测：{'已连接' if ok else '未连接'}（{detail}）")
    print("保持此窗口打开；Ctrl+C 停止。")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n已停止。")


if __name__ == "__main__":
    main()
