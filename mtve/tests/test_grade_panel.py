import unittest,tempfile,threading,json,urllib.request,urllib.error
from pathlib import Path
from grade_panel import Store,serve,encode,decode,revision,default_grade
class FakeTV:
    def __init__(self):self.data=None
    def read(self):return self.data
    def write(self,data,expected):
        if revision(self.data)!=expected:raise RuntimeError("conflict")
        self.data=data;return revision(data)
class PanelTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.tv=FakeTV();self.store=Store(self.tmp.name,self.tv)
    def tearDown(self):self.tmp.cleanup()
    def test_roundtrip(self):
        r=default_grade();self.assertEqual(decode(encode(r)),r)
    def test_publish_restore(self):
        r=default_grade();r[0]["end"]=350;r[1]["start"]=350
        self.store.draft(r);a=self.store.publish(r,"default")
        self.assertEqual(self.store.state()["active"],r)
        self.assertEqual(self.store.restore("default",a),"default")
        self.assertEqual(self.store.restore(a,"default"),a)
    def test_stale(self):
        a=self.store.publish(default_grade(),"default")
        with self.assertRaises(ValueError):self.store.publish(default_grade(),"default")
        self.assertEqual(revision(self.tv.data),a)
    def test_invalid(self):
        r=default_grade();r[0]["end"]=1
        with self.assertRaises(ValueError):self.store.publish(r,"default")
        self.assertIsNone(self.tv.data)
    def test_noncanonical(self):
        with self.assertRaises(ValueError):decode(encode(default_grade()).replace(b"0\t360",b"00\t360"))
    def test_http(self):
        server=serve(self.store,0);thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        try:
            url="http://127.0.0.1:"+str(server.server_port)
            with urllib.request.urlopen(url) as f:html=f.read().decode()
            token=html.split('const token="')[1].split('"')[0]
            self.assertEqual(len(token),64)
            body=json.dumps({"rows":default_grade(),"expected":"default"}).encode()
            req=urllib.request.Request(url+"/api/publish",body,{"Content-Type":"application/json"})
            with self.assertRaises(urllib.error.HTTPError) as ex:urllib.request.urlopen(req)
            self.assertEqual(ex.exception.code,403)
            req.add_header("X-MTVE-Token",token)
            with urllib.request.urlopen(req) as f:self.assertEqual(len(json.load(f)["revision"]),64)
        finally:server.shutdown();server.server_close();thread.join()
    def test_native_version_gate_1625(self):
        from grade_panel import TV
        from unittest.mock import patch
        tv=TV("http://192.168.1.10:8099/exec")
        data=encode(default_grade());target=revision(data)
        with patch.object(tv,"exec",return_value=target) as command,patch.object(tv,"read",return_value=data):
            self.assertEqual(tv.write(data,"default"),target)
            sql=command.call_args.args[0]
            self.assertIn('-e "version [1.6.23]"',sql)
            self.assertIn('-e "version [1.6.24]"',sql)
            self.assertIn('-e "version [1.6.25]"',sql)
            self.assertNotIn('version [1.6.26]',sql)
            self.assertIn('flock -x 9',sql)
            self.assertIn('test "$actual" = "default"',sql)
