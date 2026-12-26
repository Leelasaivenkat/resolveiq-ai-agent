/* Static guest UI logic contract (not a visual/browser rendering test). */
import assert from "node:assert/strict";
import fs from "node:fs";
import vm from "node:vm";
const html=fs.readFileSync(new URL("../docs/guest-demo.html",import.meta.url),"utf8");
const fixtureText=html.match(/<script type="application\/json" id="fixtures">([\s\S]*?)<\/script>/)[1];
const script=html.match(/<script>([\s\S]*?)<\/script>/)[1];
assert(!/\b(?:fetch|XMLHttpRequest|WebSocket)\s*\(/.test(script));
assert(!/<script[^>]+src=/.test(html));assert(!/<form[\s>]/.test(html));assert(!/type="file"/.test(html));
const fixtures=JSON.parse(fixtureText);
assert.equal(Object.keys(fixtures).length,12);
assert.equal(fixtures.duplicate.potential_excess_minor,249900);assert.equal(fixtures.pending.potential_excess_minor,null);
for(const s of Object.values(fixtures))assert.equal(s.financial_actions,false);
class Node{
 constructor(tag){this.tag=tag;this.children=[];this._text="";this.className="";this.events={};this.checked=false;this.disabled=false;this.classList={toggle:(k,b)=>{let x=new Set(this.className.split(" "));b?x.add(k):x.delete(k);this.className=[...x].join(" ")}}}
 set textContent(s){this._text=String(s);this.children=[]}get textContent(){return this._text+this.children.map(x=>x.textContent).join("")}
 append(...nodes){this.children.push(...nodes)}replaceChildren(...nodes){this._text="";this.children=nodes}
 setAttribute(k,v){this[k]=v}addEventListener(k,fn){this.events[k]=fn}fire(k){this.events[k]()}
}
const ids=new Map();for(const [,tag,id] of html.matchAll(/<([a-z][a-z0-9]*)[^>]*\bid="([^"]+)"/gi)){assert(!ids.has(id));ids.set(id,new Node(tag))}
ids.get("fixtures").textContent=fixtureText;
const document={getElementById:id=>{assert(ids.has(id),id);return ids.get(id)},createElement:tag=>new Node(tag)};
vm.runInNewContext(script,{document,Intl,JSON,console});
const n=id=>ids.get(id);
assert.equal(n("decision-title").textContent,"Potential duplicate • human review");
assert.match(n("amount").textContent,/2,499/);assert.equal(n("transactions").children.length,2);assert.match(n("draft").textContent,/TXN-67302/);
assert.equal(n("approve").disabled,true);
n("approve").fire("click");assert.equal(n("review-status").textContent,"PENDING");
n("checked").checked=true;n("checked").fire("change");n("approve").fire("click");assert.equal(n("review-status").textContent,"APPROVED");
n("pending").fire("click");assert.equal(n("decision-title").textContent,"Settlement not verified");assert.equal(n("amount").textContent,"Not confirmed");assert.equal(n("review-status").textContent,"PENDING");assert.equal(n("approve").disabled,true);assert.equal(n("revision").textContent,"2");assert.match(n("audit").textContent,/approved/);
n("checked").checked=true;n("checked").fire("change");n("reject").fire("click");assert.equal(n("review-status").textContent,"REJECTED");
for(const [name,fixture] of Object.entries(fixtures)){n(name).fire("click");assert.equal(n("decision-title").textContent,fixture.title);assert.equal(n("transactions").children.length,fixture.payments.length);for(const refund of fixture.refunds)assert.match(n("refunds").textContent,new RegExp(refund.id));if(!fixture.refunds.length)assert.match(n("refunds").textContent,/No refund/);assert.equal(n("review-status").textContent,"PENDING");assert.equal(n("approve").disabled,true)}
n("reset").fire("click");assert.equal(n("revision").textContent,"1");assert.equal(n("audit").children.length,1);assert.equal(n("review-status").textContent,"PENDING");
console.log("PASS: Static guest simulation contract — twelve computed states, evidence citations, review check, approval, pending rerun invalidates approval, rejection, reset, no network/real data submission.");
