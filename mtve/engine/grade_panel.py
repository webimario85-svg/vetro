"""Local-only MTVE grade administration. A publish is explicit and CAS protected."""
import argparse, base64, hashlib, ipaddress, json, re, secrets, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
from grade_admin import PROGRAMS, default_grade, validate, save, load, atomic_write

HEADER="MTVE-GRADE-1\n"
LIMIT=65536
DEFAULT="default"
def encode(rows):
    validate(rows)
    return (HEADER+"".join(f'{r["start"]}\t{r["end"]}\t{r["key"]}\n' for r in rows)).encode("ascii")
def decode(data):
    s=data.decode("ascii")
    if not s.startswith(HEADER) or not s.endswith("\n") or len(data)>LIMIT: raise ValueError("grade format")
    rows=[]
    for line in s[len(HEADER):].splitlines():
        f=line.split("\t")
        if len(f)!=3 or not f[0].isdigit() or not f[1].isdigit() or f[2] not in PROGRAMS: raise ValueError("grade row")
        rows.append(dict(start=int(f[0]),end=int(f[1]),key=f[2],name=PROGRAMS[f[2]].name))
    validate(rows)
    if encode(rows)!=data: raise ValueError("noncanonical grade")
    return rows
def digest(data): return hashlib.sha256(data).hexdigest()
def revision(data): return DEFAULT if data is None else digest(data)
def canonical(rows):
    validate(rows)
    return decode(encode(rows))

class TV:
    def __init__(self,url):
        u=urlsplit(url)
        if u.scheme!="http" or u.path!="/exec" or u.username or u.password or u.query or u.fragment or not u.port: raise ValueError("fixed private TV /exec endpoint required")
        ip=ipaddress.ip_address(u.hostname)
        if ip.version!=4 or not ip.is_private or ip.is_loopback: raise ValueError("private TV address required")
        self.url=url
    def exec(self,cmd):
        r=Request(self.url,json.dumps({"cmd":cmd}).encode(),{"Content-Type":"application/json"},method="POST")
        with urlopen(r,timeout=8) as f: result=json.loads(f.read(200000))
        if not result.get("ok") or result.get("exit_code")!=0: raise RuntimeError("TV command failed or conflict")
        return result["output"].strip()
    def read(self):
        out=self.exec('d=/home/owner/apps_rw/org.vetromusic.native/data; p="$d/mtve-grade-live.tsv"; if test -f "$p"; then test "$(wc -c < "$p")" -le 65536 && base64 "$p"; else echo DEFAULT; fi')
        if out=="DEFAULT": return None
        data=base64.b64decode("".join(out.split()),validate=True);decode(data);return data
    def write(self,data,expected):
        if expected!=DEFAULT and not re.fullmatch(r"[0-9a-f]{64}",expected): raise ValueError("revision")
        if data is not None: decode(data)
        # No user strings enter the shell except validated hash and base64 payload.
        token=base64.b64encode(data).decode("ascii") if data is not None else ""
        target=revision(data)
        command='set -e; pkgcmd -l | grep org.vetromusic.native | grep -Fq -e "version [1.6.21]" -e "version [1.6.22]" -e "version [1.6.23]" -e "version [1.6.24]" -e "version [1.6.25]"; d=/home/owner/apps_rw/org.vetromusic.native/data; p="$d/mtve-grade-live.tsv"; exec 9>"$d/.mtve-grade.lock"; flock -x 9; actual=default; if test -f "$p"; then actual=$(sha256sum "$p" | cut -d " " -f 1); fi; test "$actual" = "'+expected+'"; '
        if data is None: command+='rm -f "$p"; echo default'
        else: command+='tmp=$(mktemp "$d/.grade.XXXXXX"); trap \'rm -f "$tmp"\' EXIT; printf %s "'+token+'" | base64 -d > "$tmp"; test "$(sha256sum "$tmp" | cut -d " " -f 1)" = "'+target+'"; chmod 644 "$tmp"; mv -f "$tmp" "$p"; sha256sum "$p" | cut -d " " -f 1'
        if self.exec(command)!=target: raise RuntimeError("TV revision not acknowledged")
        if revision(self.read())!=target: raise RuntimeError("TV readback mismatch")
        return target

class Store:
    def __init__(self,root,tv):
        self.root=Path(root);self.root.mkdir(parents=True,exist_ok=True)
        self.history=self.root/"revisions";self.history.mkdir(exist_ok=True)
        self.tv=tv;self.lock=threading.RLock()
    def remember(self,data):
        if data is not None:
            p=self.history/(digest(data)+".tsv")
            if not p.exists(): atomic_write(p,data.decode("ascii"))
    def state(self):
        with self.lock:
            data=self.tv.read();self.remember(data)
            rows=decode(data) if data is not None else default_grade()
            draft=self.root/"draft.json"
            return dict(revision=revision(data),active=rows,draft=load(draft) if draft.exists() else rows,
                        programs={k:b.name for k,b in PROGRAMS.items()},
                        history=[DEFAULT]+[p.stem for p in sorted(self.history.glob("*.tsv"),key=lambda p:p.stat().st_mtime,reverse=True) if re.fullmatch(r"[0-9a-f]{64}",p.stem)])
    def draft(self,rows):
        with self.lock: save(self.root/"draft.json",canonical(rows))
    def publish(self,rows,expected):
        data=encode(rows)
        with self.lock:
            current=self.tv.read()
            if revision(current)!=expected: raise ValueError("grade changed; reload")
            self.remember(current)
            result=self.tv.write(data,expected);self.remember(data);return result
    def restore(self,target,expected):
        with self.lock:
            if target==DEFAULT: data=None
            elif isinstance(target,str) and re.fullmatch(r"[0-9a-f]{64}",target):
                data=(self.history/(target+".tsv")).read_bytes()
                if digest(data)!=target: raise ValueError("history integrity")
                decode(data)
            else: raise ValueError("revision")
            current=self.tv.read()
            if revision(current)!=expected: raise ValueError("grade changed; reload")
            self.remember(current)
            return self.tv.write(data,expected)

def serve(store,port):
    token=secrets.token_hex(32)
    html=Path(__file__).with_name("grade_panel.html").read_text(encoding="utf-8")
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):pass
        def answer(self,code,body,kind="application/json"):
            data=body.encode("utf-8") if isinstance(body,str) else json.dumps(body,ensure_ascii=False).encode("utf-8")
            self.send_response(code);self.send_header("Content-Type",kind+"; charset=utf-8");self.send_header("Cache-Control","no-store");self.send_header("X-Content-Type-Options","nosniff");self.send_header("X-Frame-Options","DENY");self.send_header("Content-Length",str(len(data)));self.end_headers();self.wfile.write(data)
        def trusted(self):
            return self.headers.get("Host")=="127.0.0.1:"+str(self.server.server_port)
        def do_GET(self):
            if not self.trusted():return self.answer(403,{"error":"host"})
            if self.path=="/":return self.answer(200,html.replace("__TOKEN__",token),"text/html")
            if self.path!="/api/state":return self.answer(404,{"error":"not found"})
            try:self.answer(200,store.state())
            except (OSError,ValueError,RuntimeError):self.answer(503,{"error":"TV indisponivel ou grade invalida"})
        def do_POST(self):
            if not self.trusted() or not secrets.compare_digest(self.headers.get("X-MTVE-Token",""),token):return self.answer(403,{"error":"not authorized"})
            try:
                n=int(self.headers.get("Content-Length","0"))
                if not 0<n<=LIMIT:raise ValueError("size")
                body=json.loads(self.rfile.read(n))
                if self.path=="/api/draft":store.draft(body["rows"]);result="draft"
                elif self.path=="/api/publish":result=store.publish(body["rows"],body["expected"])
                elif self.path=="/api/restore":result=store.restore(body["target"],body["expected"])
                else:return self.answer(404,{"error":"not found"})
                self.answer(200,{"revision":result})
            except (ValueError,KeyError,TypeError):self.answer(409,{"error":"Grade invalida ou versao alterada. Recarregue antes de publicar."})
            except (OSError,RuntimeError):self.answer(503,{"error":"Operacao nao confirmada pela TV. Recarregue para verificar."})
    return ThreadingHTTPServer(("127.0.0.1",port),Handler)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--tv",required=True);p.add_argument("--state",type=Path,required=True);p.add_argument("--port",type=int,default=18768);a=p.parse_args()
    s=serve(Store(a.state,TV(a.tv)),a.port);print("MTVE PANEL http://127.0.0.1:"+str(s.server_port),flush=True);s.serve_forever()
