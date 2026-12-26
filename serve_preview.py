"""Tiny static server with HTTP Range support (needed for <video> streaming/seeking).

Serves the repo root; '/' shows index.html (the player page).
Range handling follows RFC 7233 single-range requests.
"""
import http.server, os, re, sys

ROOT = os.path.dirname(os.path.abspath(__file__))

class RangeHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=ROOT, **kw)

    def send_head(self):
        # directory -> index.html if present (player page at /)
        path = self.translate_path(self.path.split("?")[0])
        if os.path.isdir(path):
            index = os.path.join(path, "index.html")
            if os.path.isfile(index):
                self.path = self.path.rstrip("/") + "/index.html"
                path = index
        range_header = self.headers.get("Range")
        if not range_header or not os.path.isfile(path):
            return super().send_head()
        m = re.match(r"bytes=(\d*)-(\d*)$", range_header.strip())
        if not m:
            return super().send_head()
        size = os.path.getsize(path)
        start = int(m.group(1)) if m.group(1) else 0
        end = int(m.group(2)) if m.group(2) else size - 1
        if m.group(1) == "" and m.group(2):  # suffix: last N bytes
            start = max(0, size - int(m.group(2))); end = size - 1
        end = min(end, size - 1)
        if start > end:
            self.send_response(416)
            self.send_header("Content-Range", f"bytes */{size}")
            self.end_headers()
            return None
        length = end - start + 1
        f = open(path, "rb")
        ctype = self.guess_type(path)
        self.send_response(206)
        self.send_header("Content-type", ctype)
        self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        self.send_header("Content-Length", str(length))
        self.send_header("Accept-Ranges", "bytes")
        self.end_headers()
        self._range_file = (f, length)
        return _RangeReader(f, length)

class _RangeReader:
    def __init__(self, f, length):
        self.f, self.remaining = f, length
    def read(self, n=-1):
        if self.remaining <= 0:
            return b""
        if n < 0 or n > self.remaining:
            n = self.remaining
        data = self.f.read(n)
        self.remaining -= len(data)
        if self.remaining <= 0:
            self.f.close()
        return data

if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    httpd = http.server.ThreadingHTTPServer(("0.0.0.0", port), RangeHandler)
    print(f"serving {ROOT} on 0.0.0.0:{port}", flush=True)
    httpd.serve_forever()
