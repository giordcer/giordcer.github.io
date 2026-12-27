#!/usr/bin/env python3
"""Local preview server that mimics GitHub Pages URL handling."""

from __future__ import annotations

import argparse
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse

ROOT = Path(__file__).resolve().parent / "_site"


class PagesHandler(SimpleHTTPRequestHandler):
    def translate_path(self, path: str) -> str:
        parsed = urlparse(path)
        rel = unquote(parsed.path).lstrip("/")
        candidate = ROOT / rel
        if parsed.path.endswith("/") or parsed.path == "":
            index = (ROOT / rel / "index.html") if rel else (ROOT / "index.html")
            if index.is_file():
                return str(index)
        if candidate.is_file():
            return str(candidate)
        html = ROOT / f"{rel}.html"
        if html.is_file():
            return str(html)
        index = ROOT / rel / "index.html"
        if index.is_file():
            return str(index)
        return str(ROOT / "404.html")

    def send_head(self):
        path = self.translate_path(self.path)
        if path.endswith("404.html") and not urlparse(self.path).path.endswith("404.html"):
            self.send_response(404)
            self.send_header("Content-type", "text/html; charset=utf-8")
            data = Path(path).read_bytes()
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            return open(path, "rb")
        return super().send_head()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    server = ThreadingHTTPServer(("127.0.0.1", args.port), PagesHandler)
    print(f"Serving {ROOT} at http://127.0.0.1:{args.port}/")
    server.serve_forever()


if __name__ == "__main__":
    main()
