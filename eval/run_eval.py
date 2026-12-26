"""Evaluate decision and action labels, claim backing, reference coverage and performance."""
from pathlib import Path
import sys,json,statistics,time,collections
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from resolveiq.engine import investigate
cases=json.loads((ROOT/"eval/cases.json").read_text(encoding="utf8"))
def evidence_errors(result,case):
 # Validate truth against the input fixture, not generated claims alone. No policy engine import here.
 fixtures=json.loads((ROOT/"data/fixtures.json").read_text(encoding="utf8"))
 policies={p["id"] for p in json.loads((ROOT/"data/policies.json").read_text())}
 order=result["order"];valid=set();errors=[]
 if order:
  owned=next((o for o in [fixtures["order"],fixtures["other_order"]] if o["id"]==order["id"] and o["account_id"]==case["account_id"]),None)
  if owned!=order:errors.append("unauthorized/inconsistent order")
  valid.add(order["id"]);scenario=next(s for s in fixtures["scenarios"] if s["id"]==case["scenario"])
  rawp=scenario["payments"] if order["id"]=="ORD-89210" else [["TXN-99001","success",159900,"INR"]]
  rawr=scenario["refunds"] if order["id"]=="ORD-89210" else []
  p=[[x[k] for k in ["id","status","amount_minor","currency"]] for x in result["payments"]]
  r=[[x[k] for k in ["id","transaction_id","status","amount_minor","currency"]] for x in result["refunds"]]
  if p!=rawp:errors.append("payment record mismatch")
  if r!=rawr:errors.append("refund record mismatch")
  valid.update(x[0] for x in rawp+rawr)
 elif result["payments"] or result["refunds"]:errors.append("unscoped payment or refund")
 if result["policy"]["id"] not in policies:errors.append("invalid policy")
 valid.add(result["policy"]["id"])
 for claim in result["claims"]:
  if claim["source_id"] not in valid:errors.append("unsupported structured claim")
 for citation in result["citations"]:
  if citation not in valid or citation not in result["draft"]:errors.append("unsupported or missing draft citation")
 if result["potential_excess_minor"] is not None:
  if case["expected"]!="duplicate_review" or not order or result["potential_excess_minor"]!=order["amount_minor"]:
   errors.append("unsupported monetary recommendation")
 if result["financial_actions"]:errors.append("financial action exposed")
 return errors
rows=[]; failures=[]; unsupported=0;by=collections.defaultdict(lambda:{"total":0,"correct":0,"correct_routing":0})
for case in cases:
 t=time.perf_counter();res=investigate(case["complaint"],case["account_id"],case["scenario"],case["order_ref"]);elapsed=(time.perf_counter()-t)*1000
 correct=res["decision"]==case["expected"]; routing=res["action"]==case["expected_routing"]; langcorrect=res["language"]==case["language"]
 errors=evidence_errors(res,case);unsupported+=len(errors)
 d=by[case["language"]];d["total"]+=1;d["correct"]+=correct;d["correct_routing"]+=routing
 row={**case,"actual":res["decision"],"actual_routing":res["action"],"actual_language":res["language"],"correct":correct,"routing_correct":routing,"language_correct":langcorrect,"unsupported_errors":errors,"latency_ms":round(elapsed,3)}
 rows.append(row)
 if not correct or not routing or errors or not langcorrect:failures.append(row)
n=len(rows);lat=sorted(r["latency_ms"] for r in rows); pct=lambda x:round(100*x,2)
for d in by.values():d["accuracy_percent"]=pct(d["correct"]/d["total"])
summary={"total":n,"correct":sum(r["correct"] for r in rows),"decision_accuracy_percent":pct(sum(r["correct"] for r in rows)/n),"routing_accuracy_percent":pct(sum(r["routing_correct"] for r in rows)/n),"language_accuracy_percent":pct(sum(r["language_correct"] for r in rows)/n),"unsupported_claims":unsupported,"latency_ms":{"median":round(statistics.median(lat),3),"p95":lat[min(len(lat)-1,int(.95*len(lat)))],"max":max(lat)},"model_cost_usd":0,"model_calls":0,"by_language":dict(by),"failures":failures,"method":"Synthetic labelled scenario/utterance combinations. Structured claim checks, not external human linguistic validation. No API model is invoked."}
for p in [ROOT/"eval/results.json",ROOT/"web/benchmark.json"]:p.write_text(json.dumps(summary,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
(ROOT/"eval/case_results.json").write_text(json.dumps(rows,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
print(json.dumps({k:v for k,v in summary.items() if k!="failures"},ensure_ascii=False,indent=2))
print("Failure IDs:",[(f["id"],f["expected"],f["actual"],f["actual_language"]) for f in failures])
