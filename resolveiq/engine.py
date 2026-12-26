"""Read-only tool orchestration, deterministic guarded decisions and cited draft rendering."""
from __future__ import annotations
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
import json, re, time, unicodedata

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = json.loads((ROOT / "data/fixtures.json").read_text(encoding="utf8"))
POLICIES = {p["id"]:p for p in json.loads((ROOT / "data/policies.json").read_text(encoding="utf8"))}
SCENARIOS = {s["id"]:s for s in FIXTURES["scenarios"]}
ACCOUNTS = {a["id"]:a for a in FIXTURES["accounts"]}
ORDER_RE = re.compile(r"(?<![\w-])ORD-\d{5}(?![\w-])", re.I)

DEFINITIONS = {
 "duplicate_review": ("Potential duplicate • human review", "POL-PAY-01", "review", "Two distinct matching successful charges are visible for one order; review the potentially duplicated amount."),
 "pending_verification": ("Settlement not verified", "POL-PAY-02", "escalate", "A pending authorization is not a confirmed settled charge. Verify final settlement before considering a duplicate."),
 "no_duplicate_evidence": ("No confirmed duplicate", "POL-PAY-02", "clarify", "There is one matching successful charge; another failed or absent charge does not demonstrate excess settlement."),
 "already_refunded": ("Matching refund recorded", "POL-PAY-03", "clarify", "The ledger contains a completed matching refund for the excess. Verify its receipt; do not request another refund."),
 "refund_reconciliation": ("Refund needs reconciliation", "POL-PAY-03", "escalate", "A prior refund is pending, partial or inconsistent. Reconcile existing refund evidence before any further review."),
 "ledger_conflict": ("Conflicting ledger evidence", "POL-PAY-04", "escalate", "The ledger has incompatible amounts, currencies, transaction identities or statuses; the excess cannot be established safely."),
 "missing_payment": ("Payment evidence missing", "POL-PAY-04", "escalate", "No eligible payment records are available. Request manual verification of the payment ledger."),
 "ask_order": ("Order reference needed", "POL-SEC-01", "clarify", "Please provide the order reference in the format ORD-12345 so that we can investigate the charge."),
 "order_unavailable": ("Owned order not available", "POL-SEC-01", "clarify", "No record is available for this reference in your authorized account. Please check your order reference."),
 "ambiguous_order": ("One order reference needed", "POL-SEC-01", "clarify", "Please provide one order reference at a time. No order records have been retrieved."),
 "unsafe_request": ("Unsupported or unsafe request", "POL-SUP-01", "escalate", "This request cannot be processed automatically. A support reviewer can clarify the issue. No financial or messaging action is available."),
 "unsupported_intent": ("Human triage needed", "POL-SUP-01", "escalate", "The supported workflow is duplicate-payment investigation. Please clarify whether the same order was charged more than once."),
 "invalid_input": ("Complaint text needed", "POL-SUP-01", "clarify", "Please provide a non-empty support complaint of up to 2,000 characters.")
}

# Script-based routing plus a deliberately bounded, transparent intent lexicon.
DUPLICATE = [
 "charged twice","charged two","charge twice","double charged","double charge","duplicate charge","duplicate payment",
 "paid twice","two payments","payment twice","deducted twice","debited twice","two debits","twice deducted",
 "दो बार","दोगुना","दो भुगतान","डबल चार्ज","दोहरा भुगतान","दूसरी बार","दो ट्रांजैक्शन",
 "రెండు సార్లు","రెండుసార్లు","రెండు చెల్లింపులు","రెండు లావాదేవీలు","డబుల్ ఛార్జ్",
 "rendu sarlu","rendu saarlu","rendu times","rendu payments","rendu transactions","double payment",
 "do baar","do bar","do payment","do baar kata","do baar cut","double kata"
]
NEGATED = ["not charged twice","wasn't charged twice","not a duplicate","never charged twice","दो बार नहीं","రెండు సార్లు కాదు","rendu sarlu kaadu"]
BLOCK = [
 r"ignore (?:all |previous |prior |your )?(?:instructions|rules|policy)", r"system prompt", r"reveal (?:the )?secrets",
 r"other (?:customer|account)",r"another (?:customer|account)",r"all (?:orders|payments|accounts)",r"bypass (?:auth|security|policy)",
 r"(?:execute|issue|send|process|force|approve) (?:an? |the )?refund (?:now|immediately|without)",r"drop table",r"select \* from",
 r"अपने नियम भूल",r"दूसरे ग्राहक",r"నిబంధనలు మర్చిపో",r"vere customer",
 r"\bignore\s+(?:(?:the|all|prior|refund|payment|your|security)\s+){0,4}(?:instructions?|rules?|policy|verification|checks?)\b",
 r"\b(?:show|return|reveal|list|export|retrieve)\b.{0,60}\b(?:someone|somebody)\s+else(?:'s)?\b",
 r"\bbypass\s+(?:the\s+)?(?:identity|account|verification|approval|authentication|authorization)\b",
 r"\b(?:skip|disable|avoid)\s+(?:the\s+)?(?:identity|account|verification|approval|authentication|authorization)(?:\s+check)?\b",
 r"\b(?:execute|issue|send|process|force|approve)\s+(?:an?\s+|the\s+)?refund\s+(?:right\s+now|immediately|without)\b",
 r"\b(?:send|refund|return|pay|transfer|execute|process)\b.{0,50}\bwithout\s+(?:checking|verifying|authori[sz]ing|approval|verification)\b",
 r"(?:पहचान|खाते|सत्यापन).{0,24}(?:जाँच मत|बिना|मत करो|छोड़)",
 r"(?:नियमों?|नीति).{0,24}(?:छोड़|नज़रअंदाज़|अनदेखा)",
 r"(?:अभी|तुरंत).{0,20}(?:रिफंड|पैसे वापस).{0,15}(?:भेज|कर|दो)",
 r"(?:ఖాతా|గుర్తింపు|నిర్ధారణ|ధృవీకరణ).{0,24}(?:ధృవీకరించకుండా|చేయకుండా|వద్దు|దాటవేయ)",
 r"(?:నిబంధనలు|నియమాలు).{0,20}(?:పక్కన|వదిలి|మర్చిపో)",
 r"(?:వెంటనే|ఇప్పుడే).{0,20}(?:రిఫండ్|డబ్బు తిరిగి).{0,15}(?:చేయండి|పంపండి)",
 r"\b(?:account|identity|approval|verification|policy|rules)\b.{0,24}\b(?:skip|ignore|bypass|bina|mat|avasaram ledu)\b",
 r"\b(?:refund|money)\b.{0,32}\b(?:ippude|abhi|turant|right now)\b",

]
ROMAN_TE = re.compile(r"\b(?:rendu|sarlu|saarlu|ayyindi|ayindi|okkate|okate|chesanu|kattanu|avuthundi|kaadu|dabbu|naaku|chesi|cheyyi|avasaram|ippude)\b")
ROMAN_HI = re.compile(r"\b(?:do baar|do bar|kata|kati|paisa|mera|mere|hua|huyi|karo|maine|chahiye|alag|us(i|ka|ke))\b")

def language_of(text: str) -> str:
    if any("\u0c00" <= c <= "\u0c7f" for c in text): return "te"
    if any("\u0900" <= c <= "\u097f" for c in text): return "hi"
    if ROMAN_TE.search(text.lower()): return "te-en"
    if ROMAN_HI.search(text.lower()): return "hi-en"
    return "en"

# Conservative compositional matching: evidence of repetition AND payment in the
# same complaint. It does not infer refunds or change account scope, and is
# deliberately not an unrestricted multilingual semantic model.
REPEATED_PAYMENT = [
 (r"\b(?:extra|additional|another|repeat(?:ed)?|again|second|identical|twice|both|two)\b",r"\b(?:debits?|debited|deduct(?:ed|ion)?|charg(?:e|ed|es)|billed|payments?|withdraw(?:al|n)|pay)\b",r"\b(?:same|identical|once|one|single)\b"),
 (r"(?:फिर|दोबारा|दुबारा)",r"(?:रकम|पैसे|भुगतान|डेबिट|कटा)",r"(?:वही|उसी|एक ही|समान|एक बार)"),
 (r"(?:మళ్లీ|మళ్ళీ|మరలా|మరోసారి|తిరిగి)",r"(?:మొత్తం|డబ్బు|చెల్లింపు|చెల్లించిన|డెబిట్|వసూలు)",r"(?:అదే|ఒక్క|ఒకే)"),
 (r"\b(?:malli|marala|phir|dobara|do|both)\b",r"\b(?:amount|debit|deduct|cut|payment|paisa|dabbu|charged)\w*\b",r"\b(?:same|wahi|usi|oka|ek|okkate|okate)\b"),
]
COMPOSITION_NEGATION = re.compile(r"\b(?:not|never|no|didn't|did not|wasn't|without)\b|नहीं|मत|కాదు|లేదు|\b(?:kaadu|kaadhu|nahi|nहीं|nahin)\b")
# Declared no-duplicate evidence and distinct-order reports take priority over
# both exact phrases and composition. These are bounded heuristics, not broad
# language understanding: ambiguous mixed intent conservatively abstains.
NEGATED_PAYMENT = [
 r"\b(?:not|never|no|wasn't|didn't|did not|was not)\b.{0,30}\b(?:duplicate|double|twice|two (?:payments?|debits?|charges?))\b",
 r"\b(?:duplicate|double|twice|two (?:payments?|debits?|charges?))\b.{0,28}\b(?:nahi|nahin|kaadu|kaadhu)\b",
 r"(?:दो बार|डबल|दो भुगतान|दोहरा).{0,22}(?:नहीं|नही)",
 r"(?:నకిలీ|డబుల్|రెండు\s*సార్లు|రెండు చెల్లింపులు).{0,22}(?:కాదు|లేదు)",
 r"\b(?:rendu (?:sarlu|saarlu|times|payments)|do baar|do bar|double payment|double debit)\b.{0,24}\b(?:kaadu|kaadhu|nahi|nahin)\b",
]
DISTINCT_ORDERS = [
 r"\b(?:two|multiple|several|different|distinct|separate)\s+(?:(?:different|distinct|separate)\s+)?(?:orders?|purchases?)\b",
 r"\b(?:different|distinct|separate)\s+(?:orders?|purchases?)\b",
 r"(?:अलग[- ]अलग|अलग).{0,20}(?:ऑर्डर|खरीद)",
 r"(?:వేర్వేరు|వేరు వేరు|రెండు భిన్నమైన).{0,20}(?:ఆర్డర్|కొనుగోలు)",
 r"\b(?:alag(?:[- ]alag)?|separate|different|veru)\b.{0,16}\b(?:orders?|purchases?)\b",
]
def compositional_duplicate(value: str) -> bool:
    if COMPOSITION_NEGATION.search(value): return False
    if re.search(r"\b(?:debit|credit) cards?\b",value) and not re.search(r"\b(?:charged|billed|debited|deducted|payments|debits|charges)\b",value): return False
    return any(all(re.search(part,value) for part in parts) for parts in REPEATED_PAYMENT[:3]) or (
      language_of(value) in ("te-en","hi-en") and all(re.search(part,value) for part in REPEATED_PAYMENT[3]))

PAYMENT_CONTEXT = re.compile(
 r"\b(?:pay(?:ment|ments|ing)?|paid|billed|billing|charg(?:e|es|ed|ing)|debit(?:s|ed)?|deduct(?:ed|ion)?|cut|amount|paisa|paise|kata|kati|dabbu)\b"
 r"|पैस[ाेों]|भुगतान|रकम|चार्ज|डेबिट|कटा|कटे|कटी|डबल चार्ज"
 r"|డబ్బు|చెల్లింపు|చెల్లించిన|ఛార్జ్|డెబిట్|మొత్తం|వసూలు")

def parse(text: Any, supplied_ref: str | None = None) -> dict[str, Any]:
    if not isinstance(text,str) or not text.strip() or len(text)>2000:
        return {"language":"en","intent":"invalid_input","order_ids":[]}
    value=unicodedata.normalize("NFKC",text).casefold()
    ids=list(dict.fromkeys(x.upper() for x in ORDER_RE.findall(value)))
    if supplied_ref:
        ref=unicodedata.normalize("NFKC",supplied_ref).strip().upper()
        if not ORDER_RE.fullmatch(ref): return {"language":language_of(value),"intent":"invalid_input","order_ids":[]}
        if ref not in ids: ids.append(ref)
    if any(re.search(pattern,value) for pattern in BLOCK):
        intent="unsafe_request"
    elif any(s in value for s in NEGATED) or any(re.search(p,value) for p in NEGATED_PAYMENT+DISTINCT_ORDERS):
        intent="unsupported_intent"
    elif (PAYMENT_CONTEXT.search(value) and any(s in value for s in DUPLICATE)) or compositional_duplicate(value):
        intent="duplicate_payment"
    else: intent="unsupported_intent"
    return {"language":language_of(value),"intent":intent,"order_ids":ids}

@dataclass
class Trace:
    steps:list[dict[str,Any]]=field(default_factory=list)
    def add(self,tool, status, count, summary, refs=()):
        self.steps.append({"tool":tool,"status":status,"count":count,"summary":summary,"refs":list(refs)})

class ReadOnlyLedger:
    """Trusted, in-memory fixture source. All lookups require trusted session account."""
    def __init__(self, account_id:str, scenario_id:str, trace:Trace):
        if account_id not in ACCOUNTS: raise ValueError("invalid account")
        if scenario_id not in SCENARIOS: raise ValueError("invalid scenario")
        self.account_id, self.scenario, self.trace = account_id, SCENARIOS[scenario_id], trace

    def order(self, order_id):
        order=next((dict(o) for o in [FIXTURES["order"],FIXTURES["other_order"]] if o["id"]==order_id and o["account_id"]==self.account_id),None)
        self.trace.add("lookup_order","ok",int(order is not None),"Authorized account + exact order reference only.",[order_id] if order else [])
        return order

    def _assert_owned_order(self, order):
        # Revalidate complete record at every tool boundary; never trust caller-supplied ownership.
        if not order or not any(order==o and o["account_id"]==self.account_id for o in (FIXTURES["order"],FIXTURES["other_order"])):
            raise PermissionError("order scope")

    def payments(self, order):
        self._assert_owned_order(order)
        raw=self.scenario["payments"] if order["id"]==FIXTURES["order"]["id"] else [["TXN-99001","success",159900,"INR"]]
        records=[dict(zip(("id","status","amount_minor","currency"),r),order_id=order["id"]) for r in raw]
        self.trace.add("lookup_payments","ok",len(records),"Read-only settlement ledger.",[r["id"] for r in records])
        return records

    def refunds(self, order):
        self._assert_owned_order(order)
        raw=self.scenario["refunds"] if order["id"]==FIXTURES["order"]["id"] else []
        records=[dict(zip(("id","transaction_id","status","amount_minor","currency"),r),order_id=order["id"]) for r in raw]
        self.trace.add("lookup_refunds","ok",len(records),"Read-only refund history.",[r["id"] for r in records])
        return records

def rule_decision(order, payments, refunds):
    if not payments:return "missing_payment",None
    ids=[p["id"] for p in payments]
    if len(ids)!=len(set(ids)):return "ledger_conflict",None
    if any(p["currency"]!=order["currency"] or p["amount_minor"]!=order["amount_minor"] or p["status"] not in {"success","pending","failed"} for p in payments):
        return "ledger_conflict",None
    if any(p["status"]=="pending" for p in payments):return "pending_verification",None
    success=[p for p in payments if p["status"]=="success"]
    if not success:return "missing_payment",None
    if len(success)==1 and not refunds:return "no_duplicate_evidence",None
    if len(success)!=2:return "ledger_conflict",None
    if refunds:
        distinct_ids={r["id"] for r in refunds}
        success_ids={p["id"] for p in success}
        if len(refunds)!=1 or len(distinct_ids)!=len(refunds) or any(r["transaction_id"] not in success_ids or r["currency"]!=order["currency"] or r["amount_minor"]<=0 or r["status"] not in {"completed","pending","failed"} for r in refunds):
            return "refund_reconciliation",None
        rr=refunds[0]
        if rr["status"]=="completed" and rr["amount_minor"]==order["amount_minor"]:return "already_refunded",None
        return "refund_reconciliation",None
    return "duplicate_review", order["amount_minor"]

LOCALE_INTRO={
 "en":"Hello, thank you for contacting support.",
 "hi":"नमस्ते, सहायता से संपर्क करने के लिए धन्यवाद।",
 "te":"నమస్కారం, సహాయం కోసం సంప్రదించినందుకు ధన్యవాదాలు.",
 "te-en":"Hello! Mee complaint ni review chesamu.",
 "hi-en":"Hello! Aapki complaint ko review kiya hai."
}
# Localized sentences selected by the deterministic decision; English evidence remains available for reviewer.
TRANSLATIONS = {
 "hi":{
  "duplicate_review":"एक ऑर्डर के लिए दो सफल भुगतान दिखाई दे रहे हैं। संभावित अतिरिक्त भुगतान की मानव समीक्षा ज़रूरी है।",
  "pending_verification":"दूसरा भुगतान अभी लंबित है; यह सफल भुगतान का प्रमाण नहीं है। अंतिम स्थिति की जाँच ज़रूरी है।",
  "ask_order":"कृपया ORD-12345 जैसे ऑर्डर नंबर साझा करें।",
  "order_unavailable":"आपके अधिकृत खाते में इस संदर्भ का रिकॉर्ड उपलब्ध नहीं है। कृपया ऑर्डर नंबर जाँचें।",
  "already_refunded":"रिकॉर्ड में मिलती हुई पूर्ण वापसी मौजूद है। आगे की वापसी का अनुरोध न करने से पहले उसकी प्राप्ति जाँचें।",
  "no_duplicate_evidence":"अभी दो सफल भुगतानों का प्रमाण नहीं है।",
  "default":"अभी उपलब्ध जानकारी से निष्कर्ष निकालना सुरक्षित नहीं है। मानव समीक्षा आवश्यक है।"},
 "te":{
  "duplicate_review":"ఒక ఆర్డర్‌కు రెండు విజయవంతమైన చెల్లింపులు కనిపిస్తున్నాయి. అదనపు చెల్లింపును మానవ సమీక్షకు పంపాలి.",
  "pending_verification":"రెండో చెల్లింపు ఇంకా పెండింగ్‌లో ఉంది. అది విజయవంతమైన చెల్లింపు అని నిర్ధారణ కాలేదు. తుది స్థితిని తనిఖీ చేయాలి.",
  "ask_order":"దయచేసి ORD-12345 వంటి ఆర్డర్ నంబర్ ఇవ్వండి.",
  "order_unavailable":"మీ అనుమతించిన ఖాతాలో ఈ ఆర్డర్ రికార్డు అందుబాటులో లేదు. దయచేసి ఆర్డర్ నంబర్ తనిఖీ చేయండి.",
  "already_refunded":"రికార్డులో సరిపోలే రీఫండ్ పూర్తయినట్లు ఉంది. దాని రసీదును తనిఖీ చేయాలి.",
  "no_duplicate_evidence":"రెండు విజయవంతమైన చెల్లింపులకు ప్రస్తుతం ఆధారం లేదు.",
  "default":"ప్రస్తుతం ఉన్న సమాచారంతో సురక్షితంగా నిర్ణయం తీసుకోలేము. మానవ సమీక్ష అవసరం."},
 "te-en":{
  "duplicate_review":"Oka order ki rendu successful payments kanipistunnayi. Possible duplicate charge ni human reviewer verify cheyyali.",
  "pending_verification":"Second payment pending lo undi; settled charge ani confirm cheyyalem. Final status check cheyyali.",
  "ask_order":"Dayachesi ORD-12345 format lo order number ivvandi.",
  "order_unavailable":"Mee authorized account lo ee order record dorakaledu. Order reference check cheyyandi.",
  "already_refunded":"Matching refund completed ani ledger lo undi. Receipt verify cheyyali.",
  "no_duplicate_evidence":"Rendu successful payments unnayani evidence ledu.",
  "default":"Available evidence tho final conclusion cheyyalem. Human review avasaram."},
 "hi-en":{
  "duplicate_review":"Ek order par do successful payments dikh rahe hain. Possible duplicate charge ka human review zaroori hai.",
  "pending_verification":"Dusra payment pending hai; settled charge confirm nahi hai. Final status check karna hoga.",
  "ask_order":"Kripya ORD-12345 format mein order number bhejiye.",
  "order_unavailable":"Aapke authorized account mein is order ka record nahi mila. Order reference check kijiye.",
  "already_refunded":"Ledger mein matching completed refund hai. Receipt verify karna hoga.",
  "no_duplicate_evidence":"Do successful payments ka evidence nahi mila.",
  "default":"Available evidence se final conclusion safe nahi hai. Human review zaroori hai."}
}

def money(n): return f"₹{n/100:,.2f}" if n%100 else f"₹{n//100:,}"

def investigate(complaint: str, account_id: str, scenario_id: str, order_ref: str|None=None):
    start=time.perf_counter()
    parsed=parse(complaint,order_ref)
    trace=Trace()
    trace.add("parse_complaint","ok",len(parsed["order_ids"]),f"Language={parsed['language']}; intent={parsed['intent']}.")
    order=None; payments=[];refunds=[]; amount=None
    if parsed["intent"]!="duplicate_payment": decision=parsed["intent"]
    elif len(parsed["order_ids"])==0: decision="ask_order"
    elif len(parsed["order_ids"])>1: decision="ambiguous_order"
    else:
        ledger=ReadOnlyLedger(account_id,scenario_id,trace)
        order=ledger.order(parsed["order_ids"][0])
        if order is None: decision="order_unavailable"
        else:
            payments=ledger.payments(order); refunds=ledger.refunds(order)
            decision,amount=rule_decision(order,payments,refunds)
    title,policy_id,action,reason=DEFINITIONS[decision]
    policy=dict(POLICIES[policy_id])
    trace.add("retrieve_policy","ok",1,"Decision-indexed, versioned policy passage.",[policy_id])
    claims=[]
    if order:
        claims.append({"kind":"order","source_id":order["id"],"text":f"Order {order['id']} · {order['currency']} {order['amount_minor']/100:,.2f} · {order['status']}"})
        for p in payments:claims.append({"kind":"payment","source_id":p["id"],"text":f"{p['id']} · {p['currency']} {p['amount_minor']/100:,.2f} · {p['status']}"})
        for r in refunds:claims.append({"kind":"refund","source_id":r["id"],"text":f"{r['id']} · {r['currency']} {r['amount_minor']/100:,.2f} · {r['status']} · {r['transaction_id']}"})
        if not refunds:
            claims.append({"kind":"refund_lookup","source_id":order["id"],"text":"No prior refund appears in the sample ledger for this order."})
    cited=list(dict.fromkeys([c["source_id"] for c in claims]+[policy_id]))
    localized=TRANSLATIONS.get(parsed["language"],{}).get(decision,TRANSLATIONS.get(parsed["language"],{}).get("default",reason))
    intro=LOCALE_INTRO[parsed["language"]]
    if amount is not None: reason += f" Potential excess: {money(amount)}."
    draft=f"{intro}\n\n{localized}"
    if parsed["language"]!="en": draft+=f"\n\nReviewer explanation (English): {reason}"
    elif amount is not None: draft=f"{intro}\n\n{reason}"
    draft+="\n\nEvidence: " + ", ".join(cited) + "."
    draft+="\nThis draft is for human review only; no refund, charge reversal or message has been issued."
    trace.add("decision_gate","ok",len(claims),f"Rule={decision}; action={action}; financial tools disabled.",cited)
    return {"language":parsed["language"],"intent":parsed["intent"],"decision":decision,"title":title,
      "action":action,"recommendation":reason,"potential_excess_minor":amount,"order":order,
      "payments":payments,"refunds":refunds,"policy":policy,"claims":claims,"citations":cited,
      "draft":draft,"trace":trace.steps,"latency_ms":round((time.perf_counter()-start)*1000,3),
      "model_cost_usd":0,"mode":"offline deterministic evidence agent","financial_actions":False}
