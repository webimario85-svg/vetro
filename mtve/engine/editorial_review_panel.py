"""Loopback-only review station. Human attestations, not automated playback approval."""
import argparse,html,json,re,secrets
from datetime import datetime,timezone
from http.server import HTTPServer,BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import parse_qs
from grade_admin import atomic_write
from editorial_export import build
ID=re.compile(r"^[A-Za-z0-9_-]{11}$")
CHECKS=("full_playback","produced_video","no_lyrics_or_static","no_live_or_bootleg","official_upload")
def decide(candidate,form):
    ident=candidate["id"]
    if not ID.fullmatch(ident) or candidate.get("status")!="official_video_candidate":raise ValueError("not candidate")
    decision=form.get("decision")
    if decision not in ("approve","reject","hold"):raise ValueError("invalid decision")
    note=(form.get("note") or "").strip()
    if len(note)>600 or (decision=="reject" and not note):raise ValueError("review note required")
    if decision=="approve" and (any(form.get(k)!="yes" for k in CHECKS) or not note):raise ValueError("all playback checks and evidence required")
    return {"id":ident,"video_url":"https://www.youtube.com/watch?v="+ident,"approved":decision=="approve",
            "actual_video_verified":decision=="approve","review_evidence":note,"decision":decision,
            "reviewer":"local human attestation","reviewed_at":datetime.now(timezone.utc).isoformat()}
def load(p,default):
    return json.loads(p.read_text(encoding="utf-8-sig")) if p.exists() else default
def page(review,ledger,token):
    esc=html.escape;pool=review["candidates"];by={r["id"]:r for r in ledger};stats=build(review,ledger)
    cards=[]
    for r in pool:
        i=r["id"];v=by.get(i,{});state=v.get("decision","pendente")
        checks="".join(f'<label><input type="checkbox" name="{k}" value="yes"> {label}</label>' for k,label in zip(CHECKS,("Assisti ao clipe inteiro","Videoclipe produzido","Sem capa estática ou lyric video","Sem show ou bootleg","Upload oficial")))
        cards.append(f'<details><summary>{esc(r["artist"])} · {esc(r["title"])} <small>{esc(r["region"])} · {esc(state)}</small></summary><p><a href="https://www.youtube.com/watch?v={i}" target="_blank" rel="noopener noreferrer">Abrir no YouTube</a> · <a href="{esc(r["historical_source"] or "",quote=True)}" target="_blank" rel="noopener noreferrer">Fonte histórica</a></p><form method="post" action="/review"><input type="hidden" name="csrf" value="{token}"><input type="hidden" name="id" value="{i}"><div class="checks">{checks}</div><label> Evidência / motivo <textarea name="note" maxlength="600" rows="2">{esc(v.get("review_evidence",""))}</textarea></label><button name="decision" value="approve">Aprovar clipe</button> <button name="decision" value="hold">Manter pendente</button> <button name="decision" value="reject">Rejeitar</button></form></details>')
    return f'<!doctype html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>MTVÊ · Curadoria</title><style>body{{font:16px Arial,sans-serif;background:#202229;color:#fff;max-width:950px;margin:32px auto;padding:0 18px}}a{{color:#00e6ff}}small{{color:#c5c9d3;float:right}}details{{background:#2d3037;border:1px solid #414650;margin:8px 0;padding:14px;border-radius:8px}}summary{{cursor:pointer;font-weight:bold}}.checks{{display:grid;gap:8px;margin:16px 0}}textarea{{display:block;width:96%;margin:8px 0;color:#fff;background:#202229;border:1px solid #666;padding:8px}}button{{padding:9px;border-radius:5px;border:0;cursor:pointer}}button[value=approve]{{background:#00e6ff;color:#171a24}}button[value=reject]{{background:#ff008c;color:white}}</style><h1>MTVÊ · Curadoria de clipes</h1><p>{len(pool)} candidatos · {stats["approved"]} aprovados · mínimo {stats["minimum"]} ({stats["minimum_each_region"]} por região). {"Pronto para exportar" if stats["ready"] else "Exportação bloqueada"}</p><p>Assista no canal oficial. Apenas a conferência integral libera aprovação. Este painel não instala nem publica nada.</p>{"".join(cards)}</html>'
def make_handler(review_path,ledger_path,port,token):
    class Handler(BaseHTTPRequestHandler):
        def host_ok(self):return self.headers.get("Host") in (f"127.0.0.1:{port}",f"localhost:{port}")
        def reply(self,code,body):
            b=body.encode("utf-8");self.send_response(code);self.send_header("Content-Type","text/html; charset=utf-8");self.send_header("Content-Length",str(len(b)));self.send_header("Cache-Control","no-store");self.send_header("Content-Security-Policy","default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'");self.end_headers();self.wfile.write(b)
        def do_GET(self):
            if not self.host_ok() or self.path!="/":return self.reply(404,"Not found")
            self.reply(200,page(load(review_path,{}),load(ledger_path,[]),token))
        def do_POST(self):
            permitted=self.host_ok() and self.path=="/review"
            try:
                n=int(self.headers.get("Content-Length","0"))
                if not 0<n<=8192:return self.reply(400 if permitted else 403,"Invalid request")
                # Drain a bounded body before rejecting Host; otherwise Windows can
                # reset the connection before the client receives the 403.
                self.connection.settimeout(3)
                raw=self.rfile.read(n)
                if not permitted:return self.reply(403,"Forbidden")
                if len(raw)!=n:raise ValueError("truncated body")
                f={k:v[0] for k,v in parse_qs(raw.decode("utf-8"),max_num_fields=16).items()}
                if not secrets.compare_digest(f.get("csrf",""),token):return self.reply(403,"Forbidden")
                candidate=next(r for r in load(review_path,{})["candidates"] if r["id"]==f.get("id"))
                result=decide(candidate,f)
                ledger=[r for r in load(ledger_path,[]) if r["id"]!=result["id"]]+[result]
                atomic_write(ledger_path,json.dumps(ledger,ensure_ascii=False,indent=2))
            except (ValueError,StopIteration,KeyError,UnicodeError,TimeoutError):return self.reply(400,"Revisão incompleta ou inválida. Volte e confira os campos.")
            self.send_response(303);self.send_header("Location","/");self.end_headers()
        def log_message(self,*args):pass
    return Handler
def main():
    p=argparse.ArgumentParser();p.add_argument("--review",type=Path,required=True);p.add_argument("--ledger",type=Path,required=True);p.add_argument("--port",type=int,default=18769);a=p.parse_args()
    server=HTTPServer(("127.0.0.1",a.port),make_handler(a.review,a.ledger,a.port,secrets.token_urlsafe(32)))
    print(f"Review panel http://127.0.0.1:{a.port}/",flush=True);server.serve_forever()
if __name__=="__main__":main()
