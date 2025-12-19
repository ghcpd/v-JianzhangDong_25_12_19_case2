#!/usr/bin/env python3
"""Tiny HTTP server that accepts POST and writes the body to logs/notify_received.txt"""
import sys
from http.server import HTTPServer, BaseHTTPRequestHandler
import logging

logging.basicConfig(level=logging.INFO)
LOG = logging.getLogger("test_server")

class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        length = int(self.headers.get('content-length', 0))
        body = self.rfile.read(length) if length else b''
        LOG.info('received POST on %s: %s', self.path, body)
        with open('logs/notify_received.txt', 'ab') as f:
            f.write(b"PATH:" + self.path.encode() + b"\n")
            f.write(body + b"\n---\n")
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b'OK')

if __name__ == '__main__':
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8001
    server = HTTPServer(('127.0.0.1', port), Handler)
    LOG.info('starting test server on 127.0.0.1:%d', port)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.server_close()
        LOG.info('shutting down')
