import os
from http.server import BaseHTTPRequestHandler, HTTPServer

db = os.environ["DATABASE_URL"]
print("Veritabani adresi:", db, flush=True)

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"OK")

print("Servis 8000 portunda basladi", flush=True)
HTTPServer(("0.0.0.0", 8000), Handler).serve_forever()