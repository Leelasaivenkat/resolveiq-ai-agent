"""FastAPI browser entry point. All data and roles are explicitly synthetic."""
from __future__ import annotations
import os
from pathlib import Path
from fastapi import FastAPI, Depends, HTTPException, Header
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field, model_validator
from typing import Literal
from .engine import investigate, ACCOUNTS, SCENARIOS, ROOT
from .store import Store, NotFound, Conflict, Forbidden

class SessionInput(BaseModel):
    model_config=ConfigDict(extra="forbid")
    account_id: str="CUST-DEMO-01"

class InvestigationInput(BaseModel):
    model_config=ConfigDict(extra="forbid")
    complaint:str=Field(min_length=1,max_length=2000)
    order_ref:str|None=Field(default=None,max_length=30)
    scenario:str="duplicate"
    case_id:str|None=Field(default=None,max_length=32)
    expected_revision:int|None=Field(default=None,ge=1)
    @model_validator(mode="after")
    def revision_consistency(self):
        if (self.case_id is None)!=(self.expected_revision is None):
            raise ValueError("case_id and expected_revision must be supplied together")
        if not self.complaint.strip():raise ValueError("complaint cannot be blank")
        return self

class ReviewInput(BaseModel):
    model_config=ConfigDict(extra="forbid")
    revision:int=Field(ge=1)
    evidence_hash:str=Field(pattern=r"^[0-9a-f]{64}$")
    decision:Literal["approved","rejected"]
    note:str=Field(min_length=1,max_length=500)

def create_app(db_path=None):
    db_path=db_path or os.getenv("RESOLVEIQ_DB",str(ROOT/"runtime"/"resolveiq.sqlite3"))
    store=Store(db_path)
    app=FastAPI(title="ResolveIQ",version="1.0.0",description="Evidence-first fictional multilingual support investigation. No live payment or messaging tools.")
    app.state.store=store

    def auth(authorization:str|None=Header(default=None)):
        if not authorization or not authorization.startswith("Bearer "):raise HTTPException(401,"Demo session required")
        session=store.session(authorization[7:])
        if not session:raise HTTPException(401,"Invalid demo session")
        return session
    def translate_error(exc):
        if isinstance(exc,NotFound):return HTTPException(404,str(exc))
        if isinstance(exc,Forbidden):return HTTPException(403,str(exc))
        if isinstance(exc,Conflict):return HTTPException(409,str(exc))
        return HTTPException(422,str(exc))
    @app.get("/api/health")
    def health():return {"status":"ok","network_model":False,"payment_actions":False,"data":"synthetic"}
    @app.get("/api/config")
    def config():
        return {"accounts":list(ACCOUNTS.values()),"scenarios":[{k:s[k] for k in ("id","label","description")} for s in SCENARIOS.values()],
                "default_complaint":"Amount rendu sarlu cut ayyindi, but order okkate place ayyindi. ORD-89210",
                "default_order_ref":"ORD-89210"}
    @app.post("/api/session")
    def session(body:SessionInput):
        if body.account_id not in ACCOUNTS:raise HTTPException(422,"Unknown synthetic account")
        return store.new_session(body.account_id)
    @app.post("/api/investigations")
    def run(body:InvestigationInput,session=Depends(auth)):
        if session["role"]!="customer":raise HTTPException(403,"Customer role required")
        if body.scenario not in SCENARIOS:raise HTTPException(422,"Unknown demo fixture")
        result=investigate(body.complaint,session["account_id"],body.scenario,body.order_ref)
        try:return store.save(session,body.complaint,body.order_ref,body.scenario,result,body.case_id,body.expected_revision)
        except (NotFound,Conflict,Forbidden,ValueError) as e:raise translate_error(e)
    @app.get("/api/investigations/{case_id}")
    def detail(case_id:str,session=Depends(auth)):
        try:return store.detail(session,case_id)
        except NotFound as e:raise translate_error(e)
    @app.post("/api/investigations/{case_id}/review")
    def review(case_id:str,body:ReviewInput,session=Depends(auth)):
        try:return store.review(session,case_id,body.revision,body.evidence_hash,body.decision,body.note)
        except (NotFound,Conflict,Forbidden,ValueError) as e:raise translate_error(e)
    app.mount("/assets",StaticFiles(directory=ROOT/"web"),name="assets")
    @app.get("/",include_in_schema=False)
    def homepage():return FileResponse(ROOT/"web/index.html")
    return app

app=create_app()
