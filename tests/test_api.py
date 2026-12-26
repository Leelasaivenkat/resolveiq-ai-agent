import unittest,tempfile,hashlib
from pathlib import Path
from fastapi.testclient import TestClient
from resolveiq.app import create_app
from resolveiq.store import canonical_json

SAMPLE="Amount rendu sarlu cut ayyindi, but order okkate place ayyindi. ORD-89210"
class APITests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.path=Path(self.tmp.name)/"db.sqlite";self.app=create_app(self.path);self.client=TestClient(self.app)
  self.session=self.client.post("/api/session",json={}).json()
 def tearDown(self):self.client.close();self.tmp.cleanup()
 def hdr(self,role="customer",s=None):return {"Authorization":"Bearer "+(s or self.session)[role+"_token"]}
 def run_case(self,**extra):
  body={"complaint":SAMPLE,"scenario":"duplicate",**extra}
  return self.client.post("/api/investigations",json=body,headers=self.hdr())
 def review(self,c,role="reviewer",note="Checked the exact evidence snapshot",**extra):
  body={"revision":c["revision"],"evidence_hash":c["evidence_hash"],"decision":"approved","note":note,**extra}
  return self.client.post("/api/investigations/"+c["case_id"]+"/review",headers=self.hdr(role),json=body)
 def test_http_ui_entry(self):
  self.assertEqual(self.client.get("/").status_code,200);self.assertIn("Resolve with evidence",self.client.get("/").text)
  self.assertEqual(self.client.get("/assets/app.js").status_code,200);self.assertEqual(self.client.get("/assets/styles.css").status_code,200)
  self.assertEqual(self.client.get("/assets/benchmark.json").json()["total"],299)
 def test_health(self):self.assertFalse(self.client.get("/api/health").json()["payment_actions"])
 def test_config(self):self.assertEqual(len(self.client.get("/api/config").json()["scenarios"]),12)
 def test_session_unknown(self):self.assertEqual(self.client.post("/api/session",json={"account_id":"REAL"}).status_code,422)
 def test_no_token(self):self.assertEqual(self.client.post("/api/investigations",json={"complaint":SAMPLE}).status_code,401)
 def test_fake_token(self):self.assertEqual(self.client.post("/api/investigations",headers={"Authorization":"Bearer forged"},json={"complaint":SAMPLE}).status_code,401)
 def test_reviewer_cannot_investigate(self):self.assertEqual(self.client.post("/api/investigations",headers=self.hdr("reviewer"),json={"complaint":SAMPLE}).status_code,403)
 def test_invalid_input(self):
  for v in ["","   ","x"*2001]:self.assertEqual(self.run_case(complaint=v).status_code,422)
 def test_extra_account_override_rejected(self):self.assertEqual(self.run_case(account_id="CUST-DEMO-02").status_code,422)
 def test_unknown_scenario(self):self.assertEqual(self.run_case(scenario="unknown").status_code,422)
 def test_initial(self):
  res=self.run_case();self.assertEqual(res.status_code,200);c=res.json();self.assertEqual(c["revision"],1);self.assertEqual(c["review_status"],"pending");self.assertEqual(c["result"]["decision"],"duplicate_review")
 def test_human_gate(self):
  c=self.run_case().json();self.assertEqual(self.review(c,"customer").status_code,403);res=self.review(c);self.assertEqual(res.status_code,200);self.assertEqual(res.json()["review_status"],"approved");self.assertFalse(res.json()["result"]["financial_actions"])
 def test_reviewer_note_required(self):self.assertEqual(self.review(self.run_case().json(),note=" ").status_code,422)
 def test_double_review_conflict(self):
  c=self.run_case().json();self.assertEqual(self.review(c).status_code,200);self.assertEqual(self.review(c).status_code,409)
 def test_reject(self):
  c=self.run_case().json();self.assertEqual(self.review(c,decision="rejected").json()["review_status"],"rejected")
 def test_rerun_pending_stale_gate(self):
  original=self.run_case().json();self.review(original)
  rerun=self.run_case(case_id=original["case_id"],expected_revision=1,scenario="pending").json();self.assertEqual(rerun["revision"],2);self.assertEqual(rerun["review_status"],"pending")
  self.assertEqual(rerun["result"]["decision"],"pending_verification");self.assertIsNone(rerun["result"]["potential_excess_minor"]);self.assertEqual(rerun["revisions"][0]["status"],"approved")
  self.assertEqual(self.review(original).status_code,409)
 def test_wrong_hash(self):
  c=self.run_case().json();self.assertEqual(self.review(c,evidence_hash="a"*64).status_code,409)
 def test_stale_rerun(self):
  c=self.run_case().json();self.run_case(case_id=c["case_id"],expected_revision=1);self.assertEqual(self.run_case(case_id=c["case_id"],expected_revision=1).status_code,409)
 def test_cross_workspace_access(self):
  c=self.run_case().json();other=self.client.post("/api/session",json={"account_id":"CUST-DEMO-01"}).json();url="/api/investigations/"+c["case_id"]
  self.assertEqual(self.client.get(url,headers=self.hdr(s=other)).status_code,404)
  self.assertEqual(self.client.post(url+"/review",headers=self.hdr("reviewer",other),json={"revision":1,"evidence_hash":c["evidence_hash"],"decision":"approved","note":"attempt"}).status_code,404)
 def test_review_history_audit(self):
  c=self.run_case().json();c=self.review(c).json();c=self.run_case(case_id=c["case_id"],expected_revision=1,scenario="pending").json()
  previous="GENESIS";self.assertEqual(len(c["audit"]),3)
  for event in c["audit"]:
   self.assertEqual(event["previous_hash"],previous)
   payload=canonical_json([c["case_id"],event["revision"],event["actor"],event["action"],event["detail"],event["created_at"],previous]);previous=hashlib.sha256(payload.encode()).hexdigest();self.assertEqual(previous,event["event_hash"])
 def test_persistence(self):
  c=self.run_case().json();new=TestClient(create_app(self.path));self.assertEqual(new.get("/api/investigations/"+c["case_id"],headers=self.hdr()).json()["evidence_hash"],c["evidence_hash"]);new.close()
 def test_no_payment_mutation_endpoint(self):self.assertEqual(self.client.post("/api/refund",headers=self.hdr(),json={}).status_code,404)
