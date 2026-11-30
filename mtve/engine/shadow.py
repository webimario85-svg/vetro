"""Loopback-only shadow API; deliberately separate from the deployed TV cache."""
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib.parse import urlsplit,parse_qs
from datetime import datetime,timezone
from contextlib import closing
from pathlib import Path
import argparse,json,sqlite3,re
from scheduler import parse_seeds,plan,eligible

class History:
    def __init__(self,path):
        self.path=path
        with closing(self.connect()) as c, c:
            c.execute("CREATE TABLE IF NOT EXISTS plays(event_id TEXT PRIMARY KEY, clip_id TEXT NOT NULL, played_at TEXT NOT NULL)")
    def connect(self):return sqlite3.connect(self.path,timeout=5)
    def record(self,event_id,clip_id,at):
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,80}",event_id):raise ValueError("bad event id")
        if at.tzinfo is None:raise ValueError("timezone required")
        with closing(self.connect()) as c, c:
            c.execute("BEGIN IMMEDIATE")
            previous=c.execute("SELECT clip_id FROM plays WHERE event_id=?",(event_id,)).fetchone()
            if previous and previous[0]!=clip_id:raise ValueError("event conflict")
            c.execute("INSERT OR IGNORE INTO plays VALUES(?,?,?)",(event_id,clip_id,at.astimezone(timezone.utc).isoformat()))
            return previous is None
    def recent(self,rows):
        with closing(self.connect()) as c, c:
            ids=c.execute("SELECT clip_id FROM plays ORDER BY played_at DESC,rowid DESC LIMIT 100").fetchall()
        return [rows[i[0]] for i in reversed(ids) if i[0] in rows]

def make_server(rows,allowed,db,port=0):
    approved={c["id"]:c for c in eligible(rows,allowed)}
    history=History(db)
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):pass
        def respond(self,status,body):
            payload=json.dumps(body,ensure_ascii=True).encode("utf-8")
            self.send_response(status);self.send_header("Content-Type","application/json");self.send_header("Cache-Control","no-store");self.send_header("Content-Length",str(len(payload)));self.end_headers();self.wfile.write(payload)
        def do_GET(self):
            u=urlsplit(self.path);q=parse_qs(u.query)
            if u.path=="/health":return self.respond(200,{"mode":"shadow","eligible":len(approved)})
            if u.path!="/program":return self.respond(404,{"error":"not found"})
            try:
                at=datetime.fromisoformat(q["at"][0]);count=int(q.get("count",["10"])[0])
                result=plan(approved.values(),approved.keys(),at,history.recent(approved),count)
                result["mode"]="shadow";self.respond(200,result)
            except (ValueError,KeyError,TypeError):self.respond(400,{"error":"invalid request or empty pool"})
        def do_POST(self):
            if self.path!="/plays":return self.respond(404,{"error":"not found"})
            try:
                n=int(self.headers.get("Content-Length","0"))
                if not 0<n<=4096:raise ValueError("invalid length")
                body=json.loads(self.rfile.read(n));ident=body["clip_id"]
                if ident not in approved:raise ValueError("unapproved clip")
                created=history.record(body["event_id"],ident,datetime.fromisoformat(body["played_at"]))
                self.respond(201 if created else 200,{"created":created,"mode":"shadow"})
            except (ValueError,KeyError,TypeError):self.respond(400,{"error":"invalid or conflicting event"})
    return ThreadingHTTPServer(("127.0.0.1",port),Handler)

def main():
    p=argparse.ArgumentParser();p.add_argument("--seeds",type=Path,required=True);p.add_argument("--catalog",type=Path,required=True);p.add_argument("--db",type=Path,required=True);p.add_argument("--port",type=int,default=18766)
    a=p.parse_args();seeds=parse_seeds(a.seeds.read_text(encoding="utf-8-sig"))
    enriched={r["id"]:r for r in json.loads(a.catalog.read_text(encoding="utf-8-sig"))}
    rows=[{**enriched.get(r["id"],{}),**r} for r in seeds]
    server=make_server(rows,{r["id"] for r in seeds},a.db,a.port)
    print("MTVE SHADOW READY",server.server_address,flush=True)
    server.serve_forever()
if __name__=="__main__":main()
