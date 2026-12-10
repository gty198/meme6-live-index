from pathlib import Path
import importlib.util
import json
import threading
import unittest
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


ROOT = Path(__file__).parents[1]
ORIGIN = "https://gty198.github.io"


def load_bridge():
    spec = importlib.util.spec_from_file_location("meme6_ai_bridge", ROOT / "meme6-ai-bridge.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class StubMagpie(BaseHTTPRequestHandler):
    seen = []

    def log_message(self, format, *args):  # noqa: A002
        pass

    def _send(self, payload, status=200):
        body = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        StubMagpie.seen.append({"method": "GET", "path": self.path, "auth": self.headers.get("Authorization")})
        self._send({"data": [{"id": "stub/model-a", "display_name": "Stub A"}]})

    def do_POST(self):
        length = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(length)
        StubMagpie.seen.append({
            "method": "POST", "path": self.path,
            "auth": self.headers.get("Authorization"),
            "origin": self.headers.get("Origin"),
            "body": json.loads(body or b"{}"),
        })
        self._send({"choices": [{"message": {"role": "assistant", "content": "收到"}}], "model": "stub/model-a"})


class BridgeRuntimeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.upstream = ThreadingHTTPServer(("127.0.0.1", 0), StubMagpie)
        threading.Thread(target=cls.upstream.serve_forever, daemon=True).start()
        cls.bridge_module = load_bridge()
        cls.bridge_module.BridgeHandler.magpie_base = "http://127.0.0.1:%d" % cls.upstream.server_address[1]
        cls.bridge = ThreadingHTTPServer(("127.0.0.1", 0), cls.bridge_module.BridgeHandler)
        threading.Thread(target=cls.bridge.serve_forever, daemon=True).start()
        cls.base = "http://127.0.0.1:%d" % cls.bridge.server_address[1]

    @classmethod
    def tearDownClass(cls):
        cls.bridge.shutdown()
        cls.upstream.shutdown()
        cls.bridge.server_close()
        cls.upstream.server_close()

    def setUp(self):
        StubMagpie.seen.clear()

    def _request(self, path, method="GET", body=None, headers=None):
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(self.base + path, data=data, method=method, headers=headers or {})
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                return resp.status, dict(resp.headers), resp.read()
        except urllib.error.HTTPError as exc:
            return exc.code, dict(exc.headers), exc.read()

    def test_binds_loopback_only(self):
        self.assertEqual(self.bridge.server_address[0], "127.0.0.1")

    def test_preflight_allows_public_page_to_reach_local_router(self):
        status, headers, _ = self._request(
            "/v1/chat/completions", "OPTIONS",
            headers={
                "Origin": ORIGIN,
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "content-type",
                "Access-Control-Request-Private-Network": "true",
            },
        )
        self.assertEqual(status, 204)
        self.assertEqual(headers.get("Access-Control-Allow-Origin"), ORIGIN)
        self.assertEqual(headers.get("Access-Control-Allow-Private-Network"), "true")

    def test_models_are_proxied_with_cors(self):
        status, headers, body = self._request("/v1/models", headers={"Origin": ORIGIN})
        self.assertEqual(status, 200)
        self.assertEqual(headers.get("Access-Control-Allow-Origin"), ORIGIN)
        self.assertEqual(json.loads(body)["data"][0]["id"], "stub/model-a")

    def test_chat_completion_round_trip(self):
        status, headers, body = self._request(
            "/v1/chat/completions", "POST",
            body={"model": "stub/model-a", "messages": [{"role": "user", "content": "hi"}]},
            headers={"Origin": ORIGIN, "Content-Type": "application/json"},
        )
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["choices"][0]["message"]["content"], "收到")
        self.assertEqual(headers.get("Access-Control-Allow-Origin"), ORIGIN)
        self.assertEqual(StubMagpie.seen[-1]["body"]["model"], "stub/model-a")

    def test_no_credentials_are_invented(self):
        self._request("/v1/chat/completions", "POST", body={"model": "x"}, headers={"Origin": ORIGIN})
        self.assertIsNone(StubMagpie.seen[-1]["auth"])
        self.assertIsNone(StubMagpie.seen[-1]["origin"], "bridge must strip the browser Origin")

    def test_user_supplied_key_is_forwarded(self):
        self._request("/v1/chat/completions", "POST", body={"model": "x"},
                      headers={"Origin": ORIGIN, "Authorization": "Bearer gateway-key"})
        self.assertEqual(StubMagpie.seen[-1]["auth"], "Bearer gateway-key")

    def test_health_reports_upstream_state(self):
        status, _, body = self._request("/health")
        self.assertEqual(status, 200)
        payload = json.loads(body)
        self.assertTrue(payload["bridge"])
        self.assertTrue(payload["magpie"])
        self.assertEqual(payload["detail"], "1 models")

    def test_non_v1_paths_are_refused(self):
        status, _, _ = self._request("/etc/passwd")
        self.assertEqual(status, 404)

    def test_stock_chart_is_proxied_with_cors(self):
        original = getattr(self.bridge_module, "fetch_stock_chart")
        setattr(self.bridge_module, "fetch_stock_chart", lambda symbol: {
            "symbol": symbol, "company": "Stub Inc", "last": 10.5, "prevClose": 10.0, "changePct": 5.0,
            "candles": [{"t": 1, "o": 10, "h": 11, "l": 9, "c": 10.5, "v": 1000}],
        })
        try:
            status, headers, body = self._request("/stocks/chart?symbol=ANT", headers={"Origin": ORIGIN})
        finally:
            setattr(self.bridge_module, "fetch_stock_chart", original)
        self.assertEqual(status, 200)
        self.assertEqual(headers.get("Access-Control-Allow-Origin"), ORIGIN)
        payload = json.loads(body)
        self.assertEqual(payload["symbol"], "ANT")
        self.assertEqual(payload["candles"][0]["c"], 10.5)

    def test_stock_symbol_is_validated_before_fetching(self):
        status, _, body = self._request("/stocks/chart?symbol=../etc/passwd", headers={"Origin": ORIGIN})
        self.assertEqual(status, 400)
        self.assertIn("symbol", json.loads(body)["error"]["message"])

    def test_stock_upstream_failure_is_reported(self):
        original = getattr(self.bridge_module, "fetch_stock_chart")
        def boom(symbol):
            raise LookupError("没有 %s 的行情数据" % symbol)
        setattr(self.bridge_module, "fetch_stock_chart", boom)
        try:
            status, _, body = self._request("/stocks/chart?symbol=ZZZZ", headers={"Origin": ORIGIN})
        finally:
            setattr(self.bridge_module, "fetch_stock_chart", original)
        self.assertEqual(status, 502)
        self.assertIn("美股行情获取失败", json.loads(body)["error"]["message"])


class MagpieWiringContractTests(unittest.TestCase):
    def setUp(self):
        self.html = (ROOT / "index.html").read_text(encoding="utf-8")

    def test_page_defaults_to_the_local_bridge(self):
        self.assertIn("const AI_MAGPIE_BASE = 'http://127.0.0.1:3435/v1';", self.html)
        self.assertIn("const AI_MAGPIE_MODEL = 'workbuddy-ai/deepseek-v4.1-flash-sg';", self.html)

    def test_panel_detects_the_bridge_and_lists_router_models(self):
        self.assertIn("async function aiProbeMagpie()", self.html)
        self.assertIn("'http://127.0.0.1:3435/health'", self.html)
        self.assertIn('id="aiMagpieBtn"', self.html)
        self.assertIn('id="aiMagpieState"', self.html)
        self.assertIn('<datalist id="aiModelList">', self.html)

    def test_loopback_calls_do_not_require_a_key(self):
        self.assertIn("const aiIsLoopback = base =>", self.html)
        self.assertIn("if (!cfg.key && !aiIsLoopback(cfg.base))", self.html)
        self.assertIn("if (cfg.key) headers.Authorization = 'Bearer ' + cfg.key;", self.html)

    def test_bridge_files_ship_with_the_project(self):
        script = ROOT / "meme6-ai-bridge.py"
        launcher = ROOT / "meme6-ai-bridge.command"
        self.assertTrue(script.is_file())
        self.assertTrue(launcher.is_file())
        self.assertTrue(launcher.stat().st_mode & 0o111, "launcher must be executable")
        source = script.read_text(encoding="utf-8")
        self.assertIn('ALLOWED_PATHS = ("/v1/chat/completions"', source)
        self.assertIn('"Access-Control-Allow-Private-Network", "true"', source)

    def test_readme_explains_the_magpie_path(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("meme6-ai-bridge", readme)
        self.assertIn("Magpie", readme)


if __name__ == "__main__":
    unittest.main()
