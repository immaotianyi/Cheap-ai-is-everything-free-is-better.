import copy
import hashlib
import base64
import unittest
from sieve_live import review as m

TASK={"id":"T","alias":"old/repo","path":"README.md","commit":"a"*40}
META={"id":123,"full_name":"new/repo","private":False,"visibility":"public"}
RAW=b"test source"
BLOB=hashlib.sha1(b"blob "+str(len(RAW)).encode()+b"\0"+RAW).hexdigest()
FILE={"type":"file","path":"README.md","encoding":"base64","content":base64.b64encode(RAW).decode(),"sha":BLOB,"size":len(RAW)}
OLD=m.API+"/repos/old/repo"
TARGET=m.API+"/repositories/123"
SOURCE=m.API+"/repos/new/repo/contents/README.md?ref="+TASK["commit"]

class Script:
    def __init__(self,values):
        self.values=values;self.calls=[]
    def __call__(self,url):
        self.calls.append(url)
        if url not in self.values: raise AssertionError("unexpected request "+url)
        return self.values[url]

def response(status,obj=None,location=None):
    return status,location,obj,None

class LiveTests(unittest.TestCase):
    def test_repair_and_cost(self):
        s=Script({OLD:response(301,location=TARGET),TARGET:response(200,META),SOURCE:response(200,FILE)})
        b=m.run([TASK],"baseline",s);self.assertEqual(b["tasks"][0]["status"],"HOLD_UNKNOWN");self.assertEqual(len(b["trace"]),1)
        n=m.run([TASK],"candidate",s);self.assertEqual(n["tasks"][0]["blob_sha"],BLOB);self.assertEqual(len(n["trace"]),3)
        self.assertTrue(m.verify(n));self.assertTrue(m.verify(b))
    def test_bad_targets(self):
        for target in ["http://api.github.com/repositories/123","https://evil.example/repositories/123",
                       "https://api.github.com.evil.example/repositories/123","https://user@api.github.com/repositories/123",
                       "https://api.github.com:443/repositories/123","https://api.github.com/repositories/123?x=1",
                       "https://api.github.com/repositories/123#x","https://api.github.com/repos/../x",
                       "https://api.github.com/users/x","https://api.github.com/repositories/0",
                       "https://api.github.com/repositories/123\n"]:
            with self.subTest(target=target):
                s=Script({OLD:response(301,location=target)})
                r=m.run([TASK],"candidate",s)
                self.assertEqual(r["tasks"][0]["reason"],"REDIRECT_REJECTED");self.assertEqual(s.calls,[OLD])
    def test_loop_limit(self):
        s=Script({OLD:response(301,location=TARGET),TARGET:response(301,location=OLD)})
        r=m.run([TASK],"candidate",s);self.assertEqual(r["tasks"][0]["reason"],"REDIRECT_HOP_LIMIT");self.assertEqual(len(s.calls),2)
    def test_identity_mismatch(self):
        s=Script({OLD:response(301,location=TARGET),TARGET:response(200,{**META,"id":456})})
        r=m.run([TASK],"candidate",s);self.assertEqual(r["tasks"][0]["reason"],"IDENTITY_MISMATCH");self.assertEqual(len(s.calls),2)
    def test_direct_identity_mismatch(self):
        s=Script({OLD:response(200,META)})
        r=m.run([TASK],"candidate",s);self.assertEqual(r["tasks"][0]["reason"],"IDENTITY_MISMATCH")
    def test_private_metadata(self):
        s=Script({OLD:response(200,{**META,"full_name":"old/repo","private":True})})
        r=m.run([TASK],"candidate",s);self.assertEqual(r["tasks"][0]["status"],"HOLD_UNKNOWN");self.assertEqual(len(s.calls),1)
    def test_missing_source(self):
        s=Script({OLD:response(301,location=TARGET),TARGET:response(200,META),SOURCE:response(404)})
        r=m.run([TASK],"candidate",s);self.assertEqual(r["tasks"][0]["status"],"HOLD_UNKNOWN");self.assertTrue(m.verify(r))
    def test_source_redirect_not_followed(self):
        s=Script({OLD:response(301,location=TARGET),TARGET:response(200,META),SOURCE:response(301,location="https://evil.example/")})
        r=m.run([TASK],"candidate",s);self.assertEqual(r["tasks"][0]["status"],"HOLD_UNKNOWN");self.assertEqual(len(s.calls),3)
    def test_blob_corruption(self):
        s=Script({OLD:response(301,location=TARGET),TARGET:response(200,META),SOURCE:response(200,{**FILE,"sha":"b"*40})})
        r=m.run([TASK],"candidate",s);self.assertTrue(r["tasks"][0]["integrity_failure"]);self.assertFalse(m.verify(r))
    def test_budget_no_fourth_attempt(self):
        s=Script({OLD:response(404),TARGET:response(404),SOURCE:response(404)})
        r=m.Reads(3,s)
        for u in (OLD,TARGET,SOURCE):r.get("T",u)
        r.get("T",OLD);self.assertEqual(len(s.calls),3)
    def test_tamper(self):
        s=Script({OLD:response(404)})
        r=m.run([TASK],"candidate",s);self.assertTrue(m.verify(r))
        x=copy.deepcopy(r);x["tasks"][0]["adoption"]="APPROVED";self.assertFalse(m.verify(x))
        x=copy.deepcopy(r);x["trace"][0]["status"]=200;self.assertFalse(m.verify(x))
    def test_normal_same_behavior(self):
        direct={**TASK,"alias":"new/repo"};s=Script({m.API+"/repos/new/repo":response(200,META),SOURCE:response(200,FILE)})
        a=m.run([direct],"baseline",s);b=m.run([direct],"candidate",s);self.assertEqual(a["tasks"],b["tasks"]);self.assertEqual(len(a["trace"]),2);self.assertEqual(len(b["trace"]),2)
    def test_path_validation(self):
        for p in ("../file","/README.md","a//b","a/%2e%2e/b"):
            with self.subTest(p=p):
                s=Script({})
                with self.assertRaises(m.core.GateError):m.run([{**TASK,"path":p}],"candidate",s)
    def test_name_redirect(self):
        target=m.API+"/repos/new/repo";s=Script({OLD:response(301,location=target),target:response(200,META),SOURCE:response(200,FILE)})
        self.assertEqual(m.run([TASK],"candidate",s)["tasks"][0]["status"],"BOUND")
    def test_negative_wrong_commit(self):
        x={**TASK,"commit":"0"*40};src=SOURCE.replace(TASK["commit"],x["commit"])
        s=Script({OLD:response(301,location=TARGET),TARGET:response(200,META),src:response(404)})
        self.assertEqual(m.run([x],"candidate",s)["tasks"][0]["status"],"HOLD_UNKNOWN")

if __name__=="__main__": unittest.main()
