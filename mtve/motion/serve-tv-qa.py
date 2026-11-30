"""One-file, short-lived LAN QA server. No directories, credentials or public bind."""
import argparse, time
from http.server import HTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from ipaddress import ip_address
p=argparse.ArgumentParser()
p.add_argument("--bind",required=True);p.add_argument("--client",required=True)
p.add_argument("--file",type=Path,required=True);p.add_argument("--port",type=int,default=18767)
a=p.parse_args()
assert ip_address(a.bind).is_private and ip_address(a.client).is_private
data=a.file.read_bytes()
if len(data)>20_000_000:raise ValueError("QA file too large")
class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.client_address[0]!=a.client or self.path!="/ident-qa.mp4":
            self.send_error(404);return
        self.send_response(200);self.send_header("Content-Type","video/mp4")
        self.send_header("Content-Length",str(len(data)));self.end_headers();self.wfile.write(data)
        self.server.delivered=True
server=HTTPServer((a.bind,a.port),Handler);server.timeout=1;server.delivered=False
deadline=time.monotonic()+25
print("READY",flush=True)
try:
    while not server.delivered and time.monotonic()<deadline:server.handle_request()
finally:server.server_close()
print("DELIVERED" if server.delivered else "EXPIRED",flush=True)
