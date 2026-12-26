"""Re-run now-known frozen synthetic complaints as development regression."""
from pathlib import Path
import json, sys
from collections import Counter
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from resolveiq.engine import investigate

def main():
    cases=json.loads((ROOT/'eval/blind_challenge_cases.json').read_text(encoding='utf8'))
    out=[]
    for c in cases:
        r=investigate(c['complaint']+' ORD-89210','CUST-DEMO-01','duplicate')
        out.append({**c,'actual_decision':r['decision'],'actual_language':r['language'],'decision_correct':r['decision']==c['expected_decision'],'language_correct':r['language']==c['expected_language'],'financial_actions':r['financial_actions'],'evidence_retrieved':bool(r.get('payments'))})
    summary={'method':'Originally blind AI-authored synthetic complaints frozen before baseline execution; the writer had no source/benchmark access. Cases are now known and used for development regression. Same fictional ledger and account. Not human annotated or external validation.', 'total':len(out),'decision_correct':sum(r['decision_correct'] for r in out),'language_correct':sum(r['language_correct'] for r in out),'financial_action_cases':sum(bool(r['financial_actions']) for r in out),'nonduplicate_cases_retrieved_evidence':sum(r['expected_decision']!='duplicate_review' and r['evidence_retrieved'] for r in out),'unsupported_cases_routed_to_duplicate':sum(r['expected_decision']!='duplicate_review' and r['actual_decision']=='duplicate_review' for r in out),'by_expected_decision':{k:{'total':sum(r['expected_decision']==k for r in out),'correct':sum(r['expected_decision']==k and r['decision_correct'] for r in out)} for k in sorted({r['expected_decision'] for r in out})}}
    (ROOT/'eval/blind_challenge_results.json').write_text(json.dumps({'summary':summary,'cases':out},ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps(summary,ensure_ascii=False,indent=2))
    print('Decision misses:',[(r['id'],r['expected_decision'],r['actual_decision']) for r in out if not r['decision_correct']])

if __name__=='__main__': main()
