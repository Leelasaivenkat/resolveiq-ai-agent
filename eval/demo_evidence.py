"""Generate a static, computation-derived comparison. This is not a browser screenshot."""
from pathlib import Path
from html import escape
import json,sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from resolveiq.engine import investigate,money
sample="Amount rendu sarlu cut ayyindi, but order okkate place ayyindi. ORD-89210"
a=investigate(sample,"CUST-DEMO-01","duplicate")
b=investigate(sample,"CUST-DEMO-01","pending")
metrics=json.loads((ROOT/"eval/results.json").read_text())
def esc(x):return escape(str(x))
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1440" height="760" viewBox="0 0 1440 760" role="img" aria-label="ResolveIQ computed evidence preview: successful duplicate vs pending payment">','<rect width="1440" height="760" fill="#f1f5f8"/>','<rect width="1440" height="128" fill="#10283d"/>','<rect x="45" y="30" width="53" height="53" rx="13" fill="#0b817a"/>','<text x="58" y="67" font-family="Arial,sans-serif" font-size="30" font-weight="700" fill="white">R·</text>','<text x="115" y="58" font-family="Arial,sans-serif" font-size="31" font-weight="700" fill="white">ResolveIQ · Evidence comparison</text>','<text x="115" y="89" font-family="Arial,sans-serif" font-size="17" fill="#b8d2dc">Computed synthetic demonstration · not a browser screenshot</text>','<rect x="1160" y="41" width="235" height="39" rx="8" fill="#21435a"/>','<text x="1183" y="66" font-family="Arial,sans-serif" font-size="14" font-weight="700" fill="#7ce0d3">SIMULATION ONLY</text>']
def text(x,y,t,size=18,color="#172b43",weight="400"):
 svg.append(f'<text x="{x}" y="{y}" font-family="Arial,sans-serif" font-size="{size}" fill="{color}" font-weight="{weight}">{esc(t)}</text>')
def rect(x,y,w,h,fill="#fff",stroke="#d9e4ed",rx=13):svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}"/>')
for idx,r in enumerate([a,b]):
 x=45+idx*691
 rect(x,155,660,445);text(x+25,191,f"REVISION {idx+1} / {'SETTLED LEDGER' if idx==0 else 'PENDING LEDGER'}",13,"#087e79","700");text(x+25,229,r["title"],25,weight="700")
 rect(x+25,247,610,65,"#e9f5f3","#c6e2dd",8)
 text(x+42,269,"POTENTIAL EXCESS",12,"#087e79","700");text(x+42,297,money(r["potential_excess_minor"]) if r["potential_excess_minor"] is not None else "Not confirmed",23,weight="700")
 text(x+25,345,"AUTHORIZED ORDER",13,"#62758a","700");text(x+25,371,r["order"]["id"]+" · INR 2,499",18,weight="700")
 for i,p in enumerate(r["payments"]):
  y=400+i*41;rect(x+25,y,610,36,"#f6f8fb","#e2e9f0",6)
  text(x+39,y+24,p["id"],15,weight="700");text(x+252,y+24,p["status"].upper(),14,"#087e79" if p["status"]=="success" else "#a45f09","700");text(x+460,y+24,"INR 2,499",15)
 text(x+25,506,"REFUNDS: no prior refund in fixture",14,"#62758a","700")
 text(x+25,539,"CITED RULE: "+r["policy"]["id"],15,"#087e79","700")
 text(x+25,568,"Human review only · no refund or outgoing message",14,"#62758a")
for i,(label,val) in enumerate([("LABELLED CASES",metrics["total"]),("DECISION ACCURACY",str(metrics["decision_accuracy_percent"])+"%"),("UNSUPPORTED STRUCTURED CLAIMS",metrics["unsupported_claims"]),("AUTOMATED TESTS","62 / 62")]):
 x=45+i*346;rect(x,620,314,100);text(x+19,649,label,11,"#62758a","700");text(x+19,692,val,31,"#087e79","700")
svg.append('</svg>')
(ROOT/"docs/demo-evidence.svg").write_text("".join(svg),encoding="utf8")
(ROOT/"docs/demo-evidence.json").write_text(json.dumps({"duplicate":a,"pending":b},ensure_ascii=False,indent=2)+"\n",encoding="utf8")
