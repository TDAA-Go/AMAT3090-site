"""Static file server for local previews that disables caching.

python3 -m http.server sends Last-Modified but no Cache-Control, so Chrome
heuristically caches the playground's ES modules — after a rebuild an open tab
keeps running stale (or mixed old/new) JavaScript until a hard refresh.
Serving everything with no-store makes every reload pick up the latest build.
"""
import http.server
import sys


class NoCacheHandler(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    http.server.ThreadingHTTPServer(("", port), NoCacheHandler).serve_forever()
