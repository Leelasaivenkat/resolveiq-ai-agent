/* DOM contract harness (not visual browser). Real JS front end + live localhost API. */
import assert from "node:assert/strict";
import fs from "node:fs";
import vm from "node:vm";
const html=fs.readFileSync(new URL("../web/index.html",import.meta.url),"utf8");
const script=fs.readFileSync(new URL("../web/app.js",import.meta.url),"utf8");
class Node {
 constructor(tag){this.tagName=tag;this.children=[];this._text="";this.value="";this.className="";this.dataset={};this.events={};this.hidden=false;this.disabled=false;this.attributes={};this.classList={toggle:(key,force)=>{const cls=new Set(this.className.split(/\s+/).filter(Boolean));const add=force===undefined?!cls.has(key):force;if(add)cls.add(key);else cls.delete(key);this.className=[...cls].join(" ");return add}}}
 set textContent(v){this._text=String(v);this.children=[]}
 get textContent(){return this._text+this.children.map(n=>n.textContent).join("")}
 append(...nodes){this.children.push(...nodes)}
 replaceChildren(...nodes){this._text="";this.children=nodes;if(this.tagName==="select")this.value=nodes[0]?.value||""}
 addEventListener(name,fn){this.events[name]=fn}
 setAttribute(k,v){this.attributes[k]=v}
 focus(){this.focused=true}
 async fire(name){return await this.events[name]?.({target:this})}
}
const ids=new Map();for(const [,tag,id] of html.matchAll(/<([a-z][a-z0-9]*)[^>]*\bid="([^"]+)"/gi)){assert(!ids.has(id),"Duplicate DOM id "+id);const n=new Node(tag);n.id=id;ids.set(id,n)}
const nav=[...html.matchAll(/<button[^>]*data-panel="([^"]+)"/g)].map(([,id])=>{let n=new Node("button");n.dataset.panel=id;return n});
const examples=[...html.matchAll(/<button[^>]*data-example="([^"]+)"/g)].map(([,id])=>{let n=new Node("button");n.dataset.example=id;return n});
const document={getElementById:id=>{assert(ids.has(id),`Missing DOM id ${id}`);return ids.get(id)},createElement:tag=>new Node(tag),querySelectorAll:selector=>selector===".nav"?nav:selector==="[data-example]"?examples:selector===".panel"?["workspace","timeline","evaluation"].map(id=>ids.get(id)):[]};
const origin=process.env.RESOLVEIQ_TEST_ORIGIN||"http://127.0.0.1:8764";
const delay=ms=>new Promise(r=>setTimeout(r,ms));
const jsFetch=(url,options)=>fetch(new URL(url,origin),options);
const context=vm.createContext({document,Node,fetch:jsFetch,Intl,URL,console,encodeURIComponent,setTimeout:()=>1,clearTimeout:()=>{},Promise});
await vm.runInContext(script,context);
const get=id=>ids.get(id);
assert.equal(get("decision-title").textContent,"Potential duplicate • human review");
assert.match(get("amount").textContent,/2,499/);
assert.equal(get("payment-rows").children.length,2);
assert.match(get("draft").textContent,/TXN-67302/);
assert.equal(get("review-status").textContent,"PENDING");
await get("approve").fire("click");
assert.equal(get("review-status").textContent,"PENDING");assert(get("review-note").focused);
get("review-note").value="Distinct charges and no prior refund checked";
await get("approve").fire("click");assert.equal(get("review-status").textContent,"APPROVED");
assert.equal(get("approve").disabled,true);
get("scenario").value="pending";await get("scenario").fire("change");await get("run").fire("click");
assert.equal(get("decision-title").textContent,"Settlement not verified");
assert.equal(get("amount").textContent,"Not confirmed");
assert.equal(get("review-status").textContent,"PENDING");
assert.equal(get("revision-rows").children.length,2);
assert.match(get("audit-events").textContent,/Draft Approved/);
await nav.find(n=>n.dataset.panel==="timeline").fire("click");
assert.equal(get("timeline").hidden,false);assert.equal(get("workspace").hidden,true);
await nav.find(n=>n.dataset.panel==="evaluation").fire("click");
assert.match(get("eval-metrics").textContent,/299/);assert.equal(get("eval-languages").children.length,5);assert.equal(get("eval-failures").children.length,5);
await nav.find(n=>n.dataset.panel==="workspace").fire("click");
get("account").value="CUST-DEMO-02";await get("account").fire("change");get("scenario").value="duplicate";await get("run").fire("click");
assert.equal(get("decision-title").textContent,"Owned order not available");
assert.equal(get("order-card").textContent,"No authorized order retrieved.");
assert.equal(get("evidence-count").textContent,"0 RECORDS");
await examples.find(n=>n.dataset.example==="en").fire("click");get("complaint").value="I was charged twice.";get("order-ref").value="";await get("run").fire("click");
assert.equal(get("decision-title").textContent,"Order reference needed");assert.equal(get("evidence-count").textContent,"0 RECORDS");
console.log("PASS: UI DOM contract + live HTTP — initial duplicate, note validation, reviewer approval, pending rerun, stale status clearing, audit, benchmark navigation, account scope, missing reference.");
