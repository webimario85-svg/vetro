"""Exercise the actual HTTP boundary using a disposable ledger, never the live list."""
import json,tempfile,threading,unittest,http.client
from pathlib import Path
from urllib.parse import urlencode
from http.server import HTTPServer
from editorial_review_panel import make_handler,CHECKS
class HttpReviewTests(unittest.TestCase):
 def test_http_roundtrip(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);review=root/"review.json";ledger=root/"ledger.json"
   ident="aXJ_Ub1xbhw"
   r={"id":ident,"artist":"Pitty","title":"Admirável Chip Novo","region":"BR","status":"official_video_candidate","video_url":"https://www.youtube.com/watch?v="+ident,"historical_source":"https://example.com/history"}
   review.write_text(json.dumps({"candidates":[r]}),encoding="utf-8")
   server=HTTPServer(("127.0.0.1",0),make_handler(review,ledger,0,"test-token"))
   # Actual Host validation uses the assigned ephemeral port.
   port=server.server_port;server.RequestHandlerClass=make_handler(review,ledger,port,"test-token")
   th=threading.Thread(target=server.serve_forever,daemon=True);th.start()
   def request(method,path,fields=None,host=None):
    c=http.client.HTTPConnection("127.0.0.1",port,timeout=3)
    body=urlencode(fields) if fields is not None else None
    headers={"Host":host or f"127.0.0.1:{port}"}
    if body is not None:headers["Content-Type"]="application/x-www-form-urlencoded"
    try:
     c.request(method,path,body,headers);res=c.getresponse()
     return res.status,res.read().decode("utf-8")
    finally:c.close()
   try:
    code,body=request("GET","/");self.assertEqual(code,200);self.assertIn("1 candidatos",body)
    form={"id":ident,"csrf":"test-token","decision":"approve","note":"synthetic QA"}
    self.assertEqual(request("POST","/review",form)[0],400);self.assertFalse(ledger.exists())
    complete={**form,**{k:"yes" for k in CHECKS}}
    self.assertEqual(request("POST","/review",{**complete,"csrf":"wrong"})[0],403)
    self.assertEqual(request("POST","/review",complete,"evil.invalid")[0],403)
    self.assertFalse(ledger.exists())
    self.assertEqual(request("POST","/review",complete)[0],303)
    self.assertTrue(json.loads(ledger.read_text(encoding="utf-8"))[0]["approved"])
    self.assertEqual(request("POST","/review",{**form,"decision":"reject","note":"synthetic revocation"})[0],303)
    rows=json.loads(ledger.read_text(encoding="utf-8"));self.assertEqual(len(rows),1);self.assertFalse(rows[0]["approved"])
   finally:server.shutdown();server.server_close();th.join(3)
