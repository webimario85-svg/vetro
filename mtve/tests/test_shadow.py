import json,tempfile,threading,unittest
from pathlib import Path
from urllib.request import urlopen,Request
from urllib.error import HTTPError
from shadow import make_server

class ShadowTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.rows=[dict(id=f"{i:011d}",artist=f"A{i}",title=f"T{i}",region="BR",year=1999,genre="rock") for i in range(1,15)]
        self.server=make_server(self.rows,{r["id"] for r in self.rows[:-1]},Path(self.tmp.name)/"qa.sqlite3")
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True);self.thread.start()
        self.url=f"http://127.0.0.1:{self.server.server_port}"
    def tearDown(self):
        self.server.shutdown();self.server.server_close();self.thread.join();self.tmp.cleanup()
    def get(self,p):
        with urlopen(self.url+p,timeout=3) as r:return json.load(r)
    def post(self,clip,event="qa1"):
        data=json.dumps(dict(event_id=event,clip_id=clip,played_at="2026-11-30T09:00:00-03:00")).encode()
        with urlopen(Request(self.url+"/plays",data=data,headers={"Content-Type":"application/json"}),timeout=3) as r:return r.status,json.load(r)
    def test_health_and_plan(self):
        self.assertEqual(self.get("/health")["eligible"],13)
        p=self.get("/program?at=2026-11-30T09%3A00%3A00-03%3A00&count=5")
        self.assertEqual(len(p["clips"]),5);self.assertEqual(p["mode"],"shadow")
    def test_idempotent(self):
        ident=self.rows[0]["id"];self.assertEqual(self.post(ident)[0],201);self.assertEqual(self.post(ident)[0],200)
        with self.assertRaises(HTTPError):self.post(self.rows[1]["id"])
    def test_unapproved(self):
        with self.assertRaises(HTTPError):self.post(self.rows[-1]["id"])
    def test_history_changes_plan(self):
        path="/program?at=2026-11-30T09%3A00%3A00-03%3A00&count=1"
        ident=self.get(path)["clips"][0]["id"];self.post(ident)
        self.assertNotEqual(ident,self.get(path)["clips"][0]["id"])
    def test_invalid(self):
        with self.assertRaises(HTTPError):self.get("/program?at=bad")
if __name__=="__main__":unittest.main()
