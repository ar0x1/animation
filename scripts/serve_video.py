#!/usr/bin/env python3
"""Tiny static file server with HTTP Range support (for MP4 seeking/streaming).

Usage: python scripts/serve_video.py [directory] [port]
Binds 0.0.0.0 so the Arena live preview can reach it.
"""
import functools
import os
import re
import sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer


class RangeHandler(SimpleHTTPRequestHandler):
    def send_head(self):
        rng = self.headers.get('Range')
        path = self.translate_path(self.path)
        if rng and os.path.isfile(path):
            m = re.match(r'bytes=(\d+)-(\d*)$', rng.strip())
            if m:
                size = os.path.getsize(path)
                start = int(m.group(1))
                end = int(m.group(2)) if m.group(2) else size - 1
                end = min(end, size - 1)
                if start <= end < size:
                    self._file = open(path, 'rb')
                    self._file.seek(start)
                    self._length = end - start + 1
                    self.send_response(206)
                    self.send_header('Content-Type', self.guess_type(path))
                    self.send_header('Accept-Ranges', 'bytes')
                    self.send_header('Content-Range', f'bytes {start}-{end}/{size}')
                    self.send_header('Content-Length', str(self._length))
                    self.end_headers()
                    return self._file
        f = super().send_head()
        if f is not None:
            self._file = f
            self._length = None
        return f

    def copyfile(self, source, outputfile):
        if getattr(self, '_length', None) is not None:
            remaining = self._length
            while remaining > 0:
                chunk = source.read(min(65536, remaining))
                if not chunk:
                    break
                outputfile.write(chunk)
                remaining -= len(chunk)
        else:
            super().copyfile(source, outputfile)


def main():
    directory = sys.argv[1] if len(sys.argv) > 1 else '.'
    port = int(sys.argv[2]) if len(sys.argv) > 2 else 8000
    handler = functools.partial(RangeHandler, directory=directory)
    server = ThreadingHTTPServer(('0.0.0.0', port), handler)
    print(f'Serving {directory} on 0.0.0.0:{port}', flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == '__main__':
    main()
