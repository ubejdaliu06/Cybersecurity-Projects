"""Local-only project library and bounded TCP connect laboratory. No dependencies."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import errno
from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import ipaddress
import json
import mimetypes
from os.path import abspath
from pathlib import Path
import re
import socket
import threading
import time
from urllib.parse import parse_qs, unquote, urlsplit
import webbrowser


WEB = Path(__file__).resolve().parent
ROOT = WEB.parent
GITHUB = "https://github.com/CarterPerez-dev/Cybersecurity-Projects/tree/main/"
LEVELS = ("foundations", "beginner", "intermediate", "advanced")
ASSETS = {"/": "index.html", "/index.html": "index.html", "/styles.css": "styles.css",
          "/app.js": "app.js", "/favicon.svg": "favicon.svg"}
LINK = re.compile(r"(?<!!)\[([^\]]+)\]\(([^)]+)\)")
PUBLIC_PROJECT_DOCS = {"README.md", "DEMO.md", "NOTICE.md", "CONFIGURATION.md"}


def clean_text(value):
    value = LINK.sub(r"\1", value)
    value = re.sub(r"<[^>]*>", "", value)
    return value.replace("**", "").replace("\\|", "|").strip()


def inside_root(path):
    candidate = Path(abspath(ROOT / unquote(path).removeprefix("./")))
    resolved = candidate.resolve()
    if resolved != candidate or not resolved.is_relative_to(ROOT):
        raise ValueError("Shtegu nuk lejohet.")
    return resolved


def expand_documents(documents, source_directories):
    """Follow public documentation links without opening arbitrary repository files."""
    allowed = set()
    for path in documents | {"README.md"}:
        try:
            if inside_root(path).is_file():
                allowed.add(path)
        except (OSError, ValueError):
            continue
    pending = list(allowed)
    while pending:
        path = pending.pop()
        for _, raw in LINK.findall(inside_root(path).read_text(encoding="utf-8")):
            try:
                link = urlsplit(raw)
                if link.scheme or link.netloc or not link.path.endswith(".md"):
                    continue
                candidate = Path(abspath((ROOT / path).parent / unquote(link.path)))
                relative = candidate.relative_to(ROOT).as_posix()
                parts = candidate.relative_to(ROOT).parts
                synopsis = len(parts) == 3 and parts[0] == "SYNOPSES" and parts[1] in LEVELS
                source_doc = candidate.parent in source_directories and candidate.name in PUBLIC_PROJECT_DOCS
                if relative not in allowed and (synopsis or source_doc) and inside_root(relative).is_file():
                    allowed.add(relative)
                    pending.append(relative)
            except (OSError, UnicodeError, ValueError):
                continue
    return allowed


def load_catalog():
    projects, documents = [], set()
    source_directories = set()
    translations_path = WEB / "translations.json"
    translations = json.loads(translations_path.read_text(encoding="utf-8")) if translations_path.is_file() else {}
    level = None
    for line in (ROOT / "README.md").read_text(encoding="utf-8").splitlines():
        heading = re.match(r"## (Foundations|Beginner|Intermediate|Advanced) Projects", line)
        if heading:
            level = heading[1].lower()
        if level is None or not line.startswith("| **["):
            continue
        cells = re.split(r"(?<!\\)\|", line.strip("|"))
        title_match = LINK.search(cells[0])
        if not title_match:
            continue
        title, primary = title_match.groups()
        links = LINK.findall(line)
        source_paths = [path for name, path in links if name.startswith("Source")]
        if primary.startswith("./PROJECTS/"):
            source_paths.insert(0, primary)
        sources = []
        for path in dict.fromkeys(source_paths):
            candidate = inside_root(path)
            if candidate.is_dir() and path.removeprefix("./").startswith("PROJECTS/"):
                sources.append(candidate)
                source_directories.add(candidate)
        modules = []
        for name, path in links:
            if not name.startswith("Docs"):
                continue
            directory = inside_root(path)
            if directory.is_dir():
                for module in sorted(directory.glob("*.md")):
                    if module.resolve().is_relative_to(ROOT):
                        relative = module.relative_to(ROOT).as_posix()
                        module_title = module.stem.replace("-", " ").replace("_", " ").title()
                        modules.append({"title": module_title, "path": relative})
                        documents.add(relative)
        document = None
        if primary.endswith(".md") and inside_root(primary).is_file():
            document = inside_root(primary).relative_to(ROOT).as_posix()
        for source in sources:
            readme = source / "README.md"
            if readme.is_file():
                relative = readme.relative_to(ROOT).as_posix()
                documents.add(relative)
                if document is None:
                    document = relative
        if document:
            documents.add(document)
        badges = re.findall(r"!\[([^\]]+)\]", cells[1] if len(cells) > 1 else "")
        duration = next((badge for badge in badges if re.fullmatch(r"\d+(?:-\d+)?[hdw]", badge)), "")
        technologies = [badge for badge in badges if badge not in (duration, level.title()) and not badge.startswith("Step ")]
        description = clean_text(cells[0].split("<br>", 1)[-1]) if "<br>" in cells[0] else ""
        topics = clean_text(cells[2].split("<br>", 1)[0]) if len(cells) > 2 else ""
        project_id = sources[0].name if sources else re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
        localized = translations.get(title, {})
        projects.append({"id": project_id, "title": title,
                         "description": localized.get("description", description),
                         "level": level, "technologies": technologies, "duration": duration,
                         "topics": localized.get("topics", topics), "has_source": bool(sources),
                         "github": GITHUB + (sources[0].relative_to(ROOT).as_posix() if sources else primary.removeprefix("./")),
                         "document": document, "modules": list({item["path"]: item for item in modules}.values())})
    for section in ("ROADMAPS", "RESOURCES"):
        for document in (ROOT / section).glob("*.md"):
            if document.resolve().is_relative_to(ROOT):
                documents.add(document.relative_to(ROOT).as_posix())
    documents = expand_documents(documents, source_directories)
    return {"projects": projects, "counts": {
        "total": len(projects), "implemented": sum(project["has_source"] for project in projects),
        "levels": {level: sum(project["level"] == level for project in projects) for level in LEVELS},
    }}, documents


def parse_ports(value):
    if not isinstance(value, str) or not value.strip() or len(value) > 2048:
        raise ValueError("Shkruaj një portë, listë ose interval TCP.")
    ports = set()
    for part in value.split(","):
        match = re.fullmatch(r"\s*(\d{1,5})(?:\s*-\s*(\d{1,5}))?\s*", part)
        if not match:
            raise ValueError("Formati i portave: 80,443 ose 8000-8010.")
        first, last = int(match[1]), int(match[2] or match[1])
        if not 1 <= first <= last <= 65535:
            raise ValueError("Portat duhet të jenë mes 1 dhe 65535, në rend rritës.")
        if last - first >= 256:
            raise ValueError("Lejohen maksimumi 256 porta për skanim.")
        ports.update(range(first, last + 1))
        if len(ports) > 256:
            raise ValueError("Lejohen maksimumi 256 porta për skanim.")
    return sorted(ports)


def resolve_target(target):
    if not isinstance(target, str) or not target or len(target) > 253 or target != target.strip():
        raise ValueError("Shkruaj IP ose emër hosti, pa protokoll dhe pa portë.")
    try:
        address = ipaddress.ip_address(target)
        if address.is_unspecified or address.is_multicast or "%" in target:
            raise ValueError("Adresa e destinacionit nuk lejohet.")
        return socket.AF_INET6 if address.version == 6 else socket.AF_INET, str(address)
    except ValueError:
        if any(not re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?", label)
               for label in target.split(".")):
            raise ValueError("Shkruaj IP ose emër hosti të vlefshëm.") from None
        if target == "0.0.0.0":
            raise ValueError("Adresa e destinacionit nuk lejohet.") from None
    try:
        addresses = socket.getaddrinfo(target, None, type=socket.SOCK_STREAM)
    except (OSError, UnicodeError):
        raise ValueError("Hosti nuk u gjet. Kontrollo emrin ose IP-në.") from None
    family, _, _, _, endpoint = addresses[0]
    address = ipaddress.ip_address(endpoint[0])
    if address.is_unspecified or address.is_multicast:
        raise ValueError("Adresa e destinacionit nuk lejohet.")
    return family, endpoint[0]


def scan_port(family, address, port, timeout):
    started = time.monotonic()
    try:
        with socket.socket(family, socket.SOCK_STREAM) as connection:
            connection.settimeout(timeout)
            connection.connect((address, port))
        state = "OPEN"
    except TimeoutError:
        state = "FILTERED"
    except OSError as error:
        if error.errno in (errno.ECONNREFUSED, 10061):
            state = "CLOSED"
        elif error.errno in (errno.ETIMEDOUT, 10060):
            state = "FILTERED"
        else:
            state = "ERROR"
    try:
        service = socket.getservbyport(port, "tcp")
    except OSError:
        service = "—"
    return {"port": port, "state": state, "service": service,
            "latency_ms": round((time.monotonic() - started) * 1000, 1)}


def scan(payload):
    ports = parse_ports(payload.get("ports"))
    timeout = payload.get("timeout", 3)
    if isinstance(timeout, bool) or not isinstance(timeout, (int, float)) or not 0.2 <= timeout <= 3:
        raise ValueError("Koha e pritjes duhet të jetë 0.2–3 sekonda.")
    target = payload.get("target")
    started = time.monotonic()
    family, address = resolve_target(target)
    with ThreadPoolExecutor(max_workers=min(32, len(ports))) as executor:
        results = list(executor.map(lambda port: scan_port(family, address, port, timeout), ports))
    summary = {state.lower(): sum(result["state"] == state for result in results)
               for state in ("OPEN", "CLOSED", "FILTERED", "ERROR")}
    summary["total"] = len(results)
    return {"target": target, "address": address, "results": results, "summary": summary,
            "elapsed_ms": round((time.monotonic() - started) * 1000, 1)}


class Lab:
    def __init__(self):
        self.listener = None
        self.port = None
        self.lock = threading.Lock()
        self.thread = None

    def status(self):
        return {"active": self.listener is not None, "port": self.port, "target": "127.0.0.1"}

    def start(self):
        with self.lock:
            if self.listener is None:
                listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                try:
                    listener.bind(("127.0.0.1", 0))
                    listener.listen(64)
                    listener.settimeout(0.2)
                except OSError:
                    listener.close()
                    raise
                self.listener = listener
                self.port = listener.getsockname()[1]
                self.thread = threading.Thread(target=self.accept, args=(listener,), daemon=True)
                self.thread.start()
            return self.status()

    def accept(self, listener):
        while self.listener is listener:
            try:
                connection, _ = listener.accept()
                connection.close()
            except TimeoutError:
                continue
            except OSError:
                break

    def stop(self):
        with self.lock:
            if self.listener is not None:
                listener = self.listener
                self.listener = None
                listener.close()
                if self.thread is not None:
                    self.thread.join(.5)
                    self.thread = None
            return self.status()


class ApplicationServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = False

    def __init__(self, address=("127.0.0.1", 0)):
        self.catalog, self.documents = load_catalog()
        self.lab = Lab()
        self.scan_slots = threading.BoundedSemaphore(2)
        super().__init__(address, Handler)

    def server_close(self):
        self.lab.stop()
        super().server_close()


class Handler(BaseHTTPRequestHandler):
    server_version = "CyberLab/1.0"

    def setup(self):
        super().setup()
        self.connection.settimeout(5)

    def log_message(self, format, *args):
        pass

    def respond(self, status, body, content_type="application/json; charset=utf-8"):
        if not isinstance(body, bytes):
            body = json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'")
        self.end_headers()
        try:
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def local_request(self):
        port = self.server.server_address[1]
        allowed = {f"127.0.0.1:{port}", f"localhost:{port}"}
        hosts = self.headers.get_all("Host", [])
        if len(hosts) != 1 or hosts[0] not in allowed:
            self.respond(403, {"error": "Lejohet vetëm adresa lokale e aplikacionit."})
            return False
        origin = self.headers.get("Origin")
        if (origin and origin != f"http://{hosts[0]}") or self.headers.get("Sec-Fetch-Site", "none") not in ("none", "same-origin"):
            self.respond(403, {"error": "Kërkesa duhet të vijë nga kjo faqe lokale."})
            return False
        return True

    def do_GET(self):
        if not self.local_request():
            return
        request = urlsplit(self.path)
        if request.path == "/api/health":
            self.respond(200, {"ok": True, "app": "cybersecurity-projects"})
        elif request.path == "/api/catalog":
            self.respond(200, self.server.catalog)
        elif request.path == "/api/lab":
            self.respond(200, self.server.lab.status())
        elif request.path == "/api/document":
            path = parse_qs(request.query).get("path", [""])[0]
            if path not in self.server.documents:
                self.respond(404, {"error": "Dokumenti nuk është në bibliotekë."})
                return
            try:
                content = inside_root(path).read_text(encoding="utf-8")
            except (OSError, UnicodeError, ValueError):
                self.respond(404, {"error": "Dokumenti nuk mund të lexohet."})
                return
            self.respond(200, {"title": Path(path).stem.replace("-", " ").title(), "path": path, "content": content})
        elif request.path in ASSETS:
            asset = WEB / ASSETS[request.path]
            try:
                body = asset.read_bytes()
            except OSError:
                self.respond(404, {"error": "Faqja nuk u gjet."})
                return
            content_type = mimetypes.guess_type(asset.name)[0] or "application/octet-stream"
            if content_type.startswith("text/") or asset.suffix == ".js":
                content_type += "; charset=utf-8"
            self.respond(200, body, content_type)
        else:
            self.respond(404, {"error": "Faqja nuk u gjet."})

    def do_POST(self):
        if not self.local_request():
            return
        route = urlsplit(self.path).path
        if route not in ("/api/scan", "/api/lab"):
            self.respond(404, {"error": "Shtegu nuk u gjet."})
            return
        if self.headers.get_content_type() != "application/json":
            self.respond(415, {"error": "Përdor application/json."})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 4096 or self.headers.get("Transfer-Encoding"):
                raise ValueError("Kërkesa është bosh ose tepër e madhe.")
            payload = json.loads(self.rfile.read(length))
            if not isinstance(payload, dict):
                raise ValueError("Kërkesa duhet të jetë objekt JSON.")
        except (ValueError, UnicodeError):
            self.respond(400, {"error": "Kërkesë JSON e pavlefshme; maksimumi 4 KB."})
            return
        except OSError:
            self.respond(408, {"error": "Kërkesa kaloi kohën e pritjes."})
            return
        if route == "/api/lab":
            action = payload.get("action")
            if action not in ("start", "stop"):
                self.respond(400, {"error": "Zgjidh start ose stop për laboratorin."})
                return
            try:
                self.respond(200, self.server.lab.start() if action == "start" else self.server.lab.stop())
            except OSError:
                self.respond(503, {"error": "Porta e laboratorit nuk mund të hapet."})
            return
        if not self.server.scan_slots.acquire(blocking=False):
            self.respond(429, {"error": "Dy skanime po kryhen. Provo sërish pas pak."})
            return
        try:
            self.respond(200, scan(payload))
        except ValueError as error:
            self.respond(400, {"error": str(error)})
        except OSError:
            self.respond(503, {"error": "Skanimi dështoi. Kontrollo lidhjen e rrjetit."})
        finally:
            self.server.scan_slots.release()


def main():
    parser = argparse.ArgumentParser(description="Cybersecurity Projects — faqe lokale")
    parser.add_argument("--port", type=int, default=4199)
    parser.add_argument("--open", action="store_true")
    parser.add_argument("--page", default="/")
    args = parser.parse_args()
    if not 0 <= args.port <= 65535:
        parser.error("Porta duhet të jetë mes 0 dhe 65535.")
    if not args.page.startswith("/") or args.page.startswith("//") or "\r" in args.page or "\n" in args.page:
        parser.error("Faqja duhet të jetë shteg lokal.")
    try:
        server = ApplicationServer(("127.0.0.1", args.port))
    except OSError as error:
        if args.open and args.port:
            connection = HTTPConnection("127.0.0.1", args.port, timeout=1)
            try:
                connection.request("GET", "/api/health")
                response = connection.getresponse()
                health = json.loads(response.read(4096))
                if response.status == 200 and health == {"ok": True, "app": "cybersecurity-projects"}:
                    url = f"http://127.0.0.1:{args.port}{args.page}"
                    print(url, flush=True)
                    webbrowser.open(url)
                    return
            except (OSError, ValueError):
                pass
            finally:
                connection.close()
        parser.exit(1, f"Faqja nuk u nis: {error}\n")
    url = f"http://127.0.0.1:{server.server_address[1]}{args.page}"
    print(url, flush=True)
    print("Mbylle me Ctrl+C. Vetëm kompjuteri lokal ka qasje.", flush=True)
    if args.open:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
