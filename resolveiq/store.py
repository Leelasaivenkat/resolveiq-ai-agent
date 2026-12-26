"""SQLite repository for synthetic, versioned investigation snapshots."""
from __future__ import annotations
import sqlite3, secrets, hashlib, json, os
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

class NotFound(Exception):pass
class Conflict(Exception):pass
class Forbidden(Exception):pass

def now():return datetime.now(timezone.utc).isoformat(timespec="seconds")
def token_hash(token):return hashlib.sha256(token.encode()).hexdigest()
def canonical_json(value):return json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(",", ":"))

class Store:
    def __init__(self,path):
        self.path=Path(path);self.path.parent.mkdir(parents=True,exist_ok=True)
        with self.connect() as db:
            db.executescript("""
             CREATE TABLE IF NOT EXISTS sessions(
               token_hash TEXT PRIMARY KEY, workspace_id TEXT NOT NULL, role TEXT NOT NULL CHECK(role IN ('customer','reviewer')),
               account_id TEXT NOT NULL, actor TEXT NOT NULL, created_at TEXT NOT NULL);
             CREATE TABLE IF NOT EXISTS cases(
               case_id TEXT PRIMARY KEY, workspace_id TEXT NOT NULL, account_id TEXT NOT NULL, created_at TEXT NOT NULL);
             CREATE TABLE IF NOT EXISTS revisions(
               case_id TEXT NOT NULL REFERENCES cases(case_id), revision INTEGER NOT NULL,
               complaint TEXT NOT NULL, supplied_ref TEXT, scenario TEXT NOT NULL, result_json TEXT NOT NULL,
               result_hash TEXT NOT NULL, status TEXT NOT NULL CHECK(status IN ('pending','approved','rejected')),created_at TEXT NOT NULL,
               PRIMARY KEY(case_id,revision));
             CREATE TABLE IF NOT EXISTS audit(
               id INTEGER PRIMARY KEY AUTOINCREMENT,case_id TEXT NOT NULL REFERENCES cases(case_id),
               revision INTEGER NOT NULL, actor TEXT NOT NULL, action TEXT NOT NULL, detail TEXT NOT NULL, created_at TEXT NOT NULL,
               previous_hash TEXT NOT NULL,event_hash TEXT NOT NULL);
            """)
    @contextmanager
    def connect(self):
        db=sqlite3.connect(self.path,timeout=10)
        db.row_factory=sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        try:
            yield db
            db.commit()
        except Exception:
            db.rollback();raise
        finally:db.close()

    def new_session(self,account):
        workspace="WS-"+secrets.token_hex(6)
        customer=secrets.token_urlsafe(32); reviewer=secrets.token_urlsafe(32)
        with self.connect() as db:
            for token,role,actor in [(customer,"customer",account),(reviewer,"reviewer","REVIEWER-DEMO")]:
                db.execute("INSERT INTO sessions VALUES(?,?,?,?,?,?)",(token_hash(token),workspace,role,account,actor,now()))
        return {"workspace_id":workspace,"account_id":account,"customer_token":customer,"reviewer_token":reviewer,"mode":"synthetic demo roles; not production authentication"}

    def session(self,token):
        if not isinstance(token,str) or len(token)>100:return None
        with self.connect() as db:
            row=db.execute("SELECT workspace_id,role,account_id,actor FROM sessions WHERE token_hash=?",(token_hash(token),)).fetchone()
            return dict(row) if row else None

    def _scope(self,db,case_id,session):
        row=db.execute("SELECT * FROM cases WHERE case_id=? AND workspace_id=? AND account_id=?",
            (case_id,session["workspace_id"],session["account_id"])).fetchone()
        if not row:raise NotFound("case not available")
        return row

    def _audit(self,db,case_id,revision,actor,action,detail):
        prev=db.execute("SELECT event_hash FROM audit WHERE case_id=? ORDER BY id DESC LIMIT 1",(case_id,)).fetchone()
        previous=prev["event_hash"] if prev else "GENESIS"
        stamp=now()
        payload=canonical_json([case_id,revision,actor,action,detail,stamp,previous])
        digest=hashlib.sha256(payload.encode()).hexdigest()
        db.execute("INSERT INTO audit(case_id,revision,actor,action,detail,created_at,previous_hash,event_hash) VALUES(?,?,?,?,?,?,?,?)",
                   (case_id,revision,actor,action,detail,stamp,previous,digest))

    def save(self,session,complaint,supplied_ref,scenario,result,case_id=None,expected_revision=None):
        if session["role"]!="customer":raise Forbidden("customer role required")
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            if case_id:
                self._scope(db,case_id,session)
                prev=db.execute("SELECT MAX(revision) AS n FROM revisions WHERE case_id=?",(case_id,)).fetchone()["n"]
                if expected_revision!=prev:raise Conflict("latest revision changed; reload")
                revision=prev+1
            else:
                case_id="CASE-"+secrets.token_hex(6).upper();revision=1
                db.execute("INSERT INTO cases VALUES(?,?,?,?)",(case_id,session["workspace_id"],session["account_id"],now()))
            result_json=canonical_json(result); result_hash=hashlib.sha256(result_json.encode()).hexdigest()
            db.execute("INSERT INTO revisions VALUES(?,?,?,?,?,?,?,?,?)",(case_id,revision,complaint,supplied_ref,scenario,result_json,result_hash,"pending",now()))
            self._audit(db,case_id,revision,session["actor"],"investigated" if revision==1 else "scenario_rerun",
                        f"scenario={scenario}; decision={result['decision']}; evidence_sha256={result_hash}")
        return self.detail(session,case_id)

    def detail(self,session,case_id):
        with self.connect() as db:
            self._scope(db,case_id,session)
            rows=db.execute("SELECT * FROM revisions WHERE case_id=? ORDER BY revision",(case_id,)).fetchall()
            revisions=[{"revision":r["revision"],"scenario":r["scenario"],"decision":json.loads(r["result_json"])["decision"],"status":r["status"],"created_at":r["created_at"],"evidence_hash":r["result_hash"]} for r in rows]
            latest=rows[-1]
            audit=[dict(a) for a in db.execute("SELECT revision,actor,action,detail,created_at,previous_hash,event_hash FROM audit WHERE case_id=? ORDER BY id",(case_id,))]
            return {"case_id":case_id,"revision":latest["revision"],"scenario":latest["scenario"],"complaint":latest["complaint"],"order_ref":latest["supplied_ref"],
                "review_status":latest["status"],"result":json.loads(latest["result_json"]),"evidence_hash":latest["result_hash"],"revisions":revisions,"audit":audit}

    def review(self,session,case_id,revision,hash_expected,decision,note):
        if session["role"]!="reviewer":raise Forbidden("reviewer role required")
        if decision not in {"approved","rejected"}:raise ValueError("invalid review")
        if not note.strip() or len(note)>500:raise ValueError("review note required (1–500 characters)")
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            self._scope(db,case_id,session)
            row=db.execute("SELECT * FROM revisions WHERE case_id=? ORDER BY revision DESC LIMIT 1",(case_id,)).fetchone()
            if row["revision"]!=revision or row["result_hash"]!=hash_expected:raise Conflict("stale evidence; review the latest revision")
            if row["status"]!="pending":raise Conflict("revision already reviewed")
            db.execute("UPDATE revisions SET status=? WHERE case_id=? AND revision=?",(decision,case_id,revision))
            self._audit(db,case_id,revision,session["actor"],"draft_"+decision,note.strip()+"; simulation only, no send or refund")
        return self.detail(session,case_id)
