"""Loopback-only regression tests: python -m unittest discover -s web -v."""

from contextlib import redirect_stdout
from http.client import HTTPConnection
import io
import json
from os.path import abspath
import socket
import sys
import threading
import time
import unittest
from unittest.mock import patch
from urllib.parse import quote, unquote, urlsplit

import server


class CatalogTests(unittest.TestCase):
    def test_all_catalog_rows_and_actual_implementations(self):
        catalog, documents = server.load_catalog()
        self.assertEqual(catalog["counts"], {"total": 69, "implemented": 43, "levels": {
            "foundations": 3, "beginner": 21, "intermediate": 23, "advanced": 22}})
        projects = catalog["projects"]
        self.assertEqual(len({project["id"] for project in projects}), len(projects))
        scanner = next(project for project in projects if project["id"] == "simple-port-scanner")
        self.assertTrue(scanner["has_source"])
        self.assertEqual(scanner["technologies"], ["C++"])
        self.assertEqual(len(scanner["modules"]), 5)
        self.assertIn(scanner["document"], documents)
        self.assertTrue(all(server.inside_root(path).is_file() for path in documents))
        self.assertTrue(any(project["title"] == "Reverse-Engineering" for project in projects))

    def test_linked_public_documents_are_readable(self):
        _, documents = server.load_catalog()
        self.assertIn("README.md", documents)
        self.assertIn("PROJECTS/beginner/dns-lookup/DEMO.md", documents)
        self.assertIn("SYNOPSES/beginner/WiFi.Network.Scanner.md", documents)
        missing = set()
        for path in documents:
            for _, raw in server.LINK.findall(server.inside_root(path).read_text(encoding="utf-8")):
                link = urlsplit(raw)
                if link.scheme or link.netloc or not link.path.endswith(".md"):
                    continue
                candidate = server.Path(abspath((server.ROOT / path).parent / unquote(link.path)))
                if candidate.is_relative_to(server.ROOT) and candidate.is_file():
                    relative = candidate.relative_to(server.ROOT).as_posix()
                    if relative not in documents:
                        missing.add(relative)
        self.assertEqual(missing, set())

    def test_internal_symlink_cannot_expose_private_file(self):
        with patch.object(server.Path, "resolve", return_value=server.ROOT / "private" / "notes.md"):
            with self.assertRaises(ValueError):
                server.inside_root("PROJECTS/beginner/simple-port-scanner/DEMO.md")

    def test_ports_are_bounded_and_deduplicated(self):
        self.assertEqual(server.parse_ports("443, 80-82,80"), [80, 81, 82, 443])
        for value in (None, "", "0", "65536", "4-3", "1-257", "80;whoami", "80,", True):
            with self.subTest(value=value), self.assertRaises(ValueError):
                server.parse_ports(value)

    def test_timeout_target_validation(self):
        for payload in ({"target": "127.0.0.1", "ports": "80", "timeout": True},
                        {"target": "127.0.0.1", "ports": "80", "timeout": 0},
                        {"target": "127.0.0.1", "ports": "80", "timeout": float("nan")},
                        {"target": "http://127.0.0.1", "ports": "80"},
                        {"target": "127.0.0.1;whoami", "ports": "80"},
                        {"target": "0.0.0.0", "ports": "80"},
                        {"target": "224.0.0.1", "ports": "80"}):
            with self.subTest(payload=payload), self.assertRaises(ValueError):
                server.scan(payload)

    def test_resolver_encoding_failure_becomes_validation_error(self):
        with patch.object(socket, "getaddrinfo", side_effect=UnicodeError("bad hostname")):
            with self.assertRaises(ValueError):
                server.resolve_target("valid.invalid")

    def test_tcp_connect_never_waits_for_banner(self):
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0))
            listener.listen(1)
            port = listener.getsockname()[1]
            started = time.monotonic()
            result = server.scan({"target": "127.0.0.1", "ports": str(port), "timeout": .2})
            self.assertEqual(result["results"][0]["state"], "OPEN")
            self.assertLess(time.monotonic() - started, 1)
        result = server.scan({"target": "127.0.0.1", "ports": str(port), "timeout": 3})
        self.assertEqual(result["summary"]["closed"], 1)

    def test_timeout_and_network_error_are_distinct(self):
        with patch.object(socket.socket, "connect", side_effect=TimeoutError):
            self.assertEqual(server.scan_port(socket.AF_INET, "127.0.0.1", 80, .2)["state"], "FILTERED")
        with patch.object(socket.socket, "connect", side_effect=OSError(10065, "unreachable")):
            self.assertEqual(server.scan_port(socket.AF_INET, "127.0.0.1", 80, .2)["state"], "ERROR")


class HttpTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.application = server.ApplicationServer()
        cls.port = cls.application.server_address[1]
        cls.thread = threading.Thread(target=cls.application.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.application.shutdown()
        cls.application.server_close()
        cls.thread.join(2)

    def request(self, path, payload=None, headers=None, raw=None):
        connection = HTTPConnection("127.0.0.1", self.port, timeout=4)
        body = raw if raw is not None else json.dumps(payload) if payload is not None else None
        request_headers = {"Content-Type": "application/json"} if body is not None else {}
        request_headers.update(headers or {})
        connection.request("POST" if body is not None else "GET", path, body, request_headers)
        response = connection.getresponse()
        data = response.read()
        status, response_headers = response.status, dict(response.getheaders())
        connection.close()
        return status, json.loads(data), response_headers

    def test_health_catalog_headers(self):
        status, health, headers = self.request("/api/health")
        self.assertEqual(status, 200)
        self.assertEqual(health, {"ok": True, "app": "cybersecurity-projects"})
        self.assertEqual(headers["Cache-Control"], "no-store")
        self.assertEqual(headers["X-Content-Type-Options"], "nosniff")
        self.assertIn("frame-ancestors 'none'", headers["Content-Security-Policy"])
        self.assertEqual(self.request("/api/catalog")[1]["counts"]["total"], 69)

    def test_occupied_port_raises_os_error(self):
        with self.assertRaises(OSError):
            server.ApplicationServer(("127.0.0.1", self.port))

    def test_open_reuses_existing_app_and_requested_page(self):
        arguments = ["server.py", "--port", str(self.port), "--open", "--page", "/?view=scanner"]
        output = io.StringIO()
        with patch.object(sys, "argv", arguments), patch.object(server.webbrowser, "open") as open_browser:
            with redirect_stdout(output):
                self.assertIsNone(server.main())
        expected = f"http://127.0.0.1:{self.port}/?view=scanner"
        open_browser.assert_called_once_with(expected)
        self.assertIn(expected, output.getvalue())

    def test_document_allowlist(self):
        path = "PROJECTS/beginner/simple-port-scanner/learn/01-CONCEPTS.md"
        status, document, _ = self.request("/api/document?path=" + quote(path))
        self.assertEqual(status, 200)
        self.assertEqual(document["path"], path)
        self.assertIn("content", document)
        for path in ("../AGENTS.md", "web/server.py", ".git/config", "PROJECTS/beginner/simple-port-scanner/main.cpp", "../../secrets.env"):
            with self.subTest(path=path):
                self.assertEqual(self.request("/api/document?path=" + quote(path))[0], 404)
        self.assertEqual(self.request("/../README.md")[0], 404)

    def test_host_origin_fetch_site_rejection(self):
        for headers in ({"Host": "attacker.test"}, {"Origin": "https://attacker.test"},
                        {"Origin": "null"}, {"Sec-Fetch-Site": "cross-site"},
                        {"Sec-Fetch-Site": "same-site"}):
            with self.subTest(headers=headers):
                self.assertEqual(self.request("/api/lab", {"action": "start"}, headers)[0], 403)
        self.assertEqual(self.request("/api/health", headers={"Host": "attacker.test"})[0], 403)

    def test_invalid_json_and_scan_inputs(self):
        for raw in ("{", "[]", "null", '"value"', "x" * 4097):
            with self.subTest(raw=raw[:20]):
                self.assertEqual(self.request("/api/scan", raw=raw)[0], 400)
        self.assertEqual(self.request("/api/scan", {}, {"Content-Type": "text/plain"})[0], 415)
        self.assertEqual(self.request("/api/scan", {"target": "127.0.0.1", "ports": "1-65535"})[0], 400)
        self.assertEqual(self.request("/api/lab", {"action": "delete"})[0], 400)

    def test_malformed_hostname_returns_json_400(self):
        for target in ("a" * 64 + ".invalid", "a..invalid", "-start.invalid", "end-.invalid"):
            with self.subTest(target=target):
                status, payload, _ = self.request("/api/scan", {"target": target, "ports": "80"})
                self.assertEqual(status, 400)
                self.assertIn("error", payload)

    def test_scan_concurrency_limit(self):
        self.application.scan_slots.acquire()
        self.application.scan_slots.acquire()
        try:
            self.assertEqual(self.request("/api/scan", {"target": "127.0.0.1", "ports": "80"})[0], 429)
        finally:
            self.application.scan_slots.release()
            self.application.scan_slots.release()

    def test_lab_open_stop_closed(self):
        status, started, _ = self.request("/api/lab", {"action": "start"})
        self.assertEqual(status, 200)
        self.assertTrue(started["active"])
        self.assertEqual(self.request("/api/lab", {"action": "start"})[1]["port"], started["port"])
        scan_payload = {"target": "127.0.0.1", "ports": str(started["port"]), "timeout": 3}
        self.assertEqual(self.request("/api/scan", scan_payload)[1]["summary"]["open"], 1)
        self.assertEqual(self.request("/api/lab")[1]["port"], started["port"])
        stopped = self.request("/api/lab", {"action": "stop"})[1]
        self.assertFalse(stopped["active"])
        self.assertEqual(stopped["port"], started["port"])
        time.sleep(.25)
        self.assertEqual(self.request("/api/scan", scan_payload)[1]["summary"]["closed"], 1)


if __name__ == "__main__":
    unittest.main()
