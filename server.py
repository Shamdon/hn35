#!/usr/bin/env python3
from __future__ import annotations

import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent


class HtmlByDefaultHandler(SimpleHTTPRequestHandler):
    """Serve files from ROOT_DIR, allowing access to .html files without the extension."""

    def do_GET(self) -> None:
        url_path = self.path.split('?')[0]
        # Only attempt to add .html if it's not the root and has no extension
        if url_path != "/" and not Path(url_path).suffix:
            # Construct local path to check if .html file exists
            # self.directory is available because we passed it in constructor
            # Use os.path.join logic or Path /
            base_path = Path(self.directory) / url_path.lstrip('/')

            # If the file exists as is (e.g. a directory or a file without extension), let super handle it.
            # But here we want to prioritize the .html file if the extensionless one doesn't exist.
            if not base_path.exists():
                 html_path = base_path.with_name(base_path.name + ".html")
                 if html_path.exists():
                    parts = self.path.split('?', 1)
                    parts[0] += ".html"
                    self.path = "?".join(parts)

        super().do_GET()


def main() -> None:
    parser = argparse.ArgumentParser(description="Serve files out of this directory.")
    parser.add_argument("--host", default="0.0.0.0", help="Host/IP to bind (default: %(default)s)")
    parser.add_argument("--port", type=int, default=8000, help="Port to bind (default: %(default)s)")
    args = parser.parse_args()

    handler_cls = partial(HtmlByDefaultHandler, directory=str(ROOT_DIR))

    with ThreadingHTTPServer((args.host, args.port), handler_cls) as server:
        print(f"Serving {ROOT_DIR} on http://{args.host}:{args.port}")
        server.serve_forever()


if __name__ == "__main__":
    main()
