"""Neuro-Gen AI prototype API. Not for production or clinical use."""
import hashlib, hmac, json, os, secrets, sqlite3, time
from base64 import urlsafe_b64encode, urlsafe_b64decode
from datetime import datetime, timezone
from pathlib import Path
from fastapi import FastAPI, Depends, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr, Field

DB=Path(os.getenv("DATABASE_PATH","neuro_gen_ai.sqlite3"))
DATABASE_URL=os.getenv("DATABASE_URL","")
USE_POSTGRES=DATABASE_URL.startswith(("postgres://","postgresql://"))
SECRET=os.getenv("JWT_SECRET","")
API_KEY=os.getenv("OPENAI_API_KEY","")
MODEL=os.getenv("OPENAI_MODEL","gpt-4.1-mini")
GOOGLE_CLIENT_ID=os.getenv("GOOGLE_CLIENT_ID","")
app=FastAPI(title="Neuro-Gen AI API",version="0.1.0")
app.add_middleware(CORSMiddleware,allow_origins=os.getenv("CORS_ORIGINS","*").split(","),allow_methods=["GET","POST"],allow_headers=["*"])

class _PostgresConnection:
    def __init__(self, connection):
        self.connection = connection
    def __enter__(self):
        self.connection.__enter__()
        return self
    def __exit__(self, exc_type, exc, tb):
        return self.connection.__exit__(exc_type, exc, tb)
    def execute(self, sql, params=()):
        return self.connection.execute(sql.replace("?", "%s"), params)

def connect():
    if USE_POSTGRES:
        import psycopg
        from psycopg.rows import dict_row
        return _PostgresConnection(psycopg.connect(DATABASE_URL, row_factory=dict_row))
    c=sqlite3.connect(DB);c.row_factory=sqlite3.Row;return c

with connect() as c:
    if USE_POSTGRES:
        c.execute("CREATE TABLE IF NOT EXISTS users(id BIGINT PRIMARY KEY,email TEXT UNIQUE NOT NULL,name TEXT NOT NULL,salt TEXT NOT NULL,pwhash TEXT NOT NULL,created TEXT NOT NULL,email_verified INTEGER NOT NULL DEFAULT 1)")
        c.execute("CREATE TABLE IF NOT EXISTS progress(id BIGSERIAL PRIMARY KEY,user_id BIGINT NOT NULL,area TEXT NOT NULL,rating INTEGER NOT NULL,note TEXT NOT NULL,created TEXT NOT NULL)")
    else:
        c.execute("CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY,email TEXT UNIQUE NOT NULL,name TEXT NOT NULL,salt TEXT NOT NULL,pwhash TEXT NOT NULL,created TEXT NOT NULL, email_verified INTEGER NOT NULL DEFAULT 1)")
        c.execute("CREATE TABLE IF NOT EXISTS progress(id INTEGER PRIMARY KEY,user_id INTEGER NOT NULL,area TEXT NOT NULL,rating INTEGER NOT NULL,note TEXT NOT NULL,created TEXT NOT NULL)")

def b64(v): return urlsafe_b64encode(v).decode().rstrip("=")
def token(uid):
    if not SECRET: raise HTTPException(503,"Server JWT_SECRET is not configured.")
    h=b64(b'{"alg":"HS256","typ":"JWT"}');p=b64(json.dumps({"sub":str(uid),"exp":int(time.time())+86400}).encode());body=h+"."+p
    return body+"."+b64(hmac.new(SECRET.encode(),body.encode(),hashlib.sha256).digest())
def user_id(authorization:str|None=Header(default=None)):
    try:
        raw=authorization.split(" ",1)[1];h,p,s=raw.split(".");body=h+"."+p
        expected=b64(hmac.new(SECRET.encode(),body.encode(),hashlib.sha256).digest())
        data=json.loads(urlsafe_b64decode(p+"="*(-len(p)%4)))
        if not SECRET or not hmac.compare_digest(s,expected) or int(data["exp"])<int(time.time()): raise ValueError()
        return int(data["sub"])
    except Exception: raise HTTPException(401,"Sign in required or session expired.")

class Register(BaseModel):
    email:EmailStr
    password:str=Field(min_length=10,max_length=128)
    display_name:str=Field(min_length=1,max_length=80)
class Login(BaseModel):
    email:EmailStr
    password:str=Field(min_length=1,max_length=128)
class GoogleLogin(BaseModel):
    id_token:str=Field(min_length=20,max_length=4096)
class Entry(BaseModel):
    area:str=Field(min_length=2,max_length=60)
    rating:int=Field(ge=1,le=5)
    note:str=Field(default="",max_length=1000)
class Chat(BaseModel):
    message:str=Field(min_length=2,max_length=3000)

@app.get("/health")
def health(): return {"status":"ok","service":"neuro-gen-ai-api","version":"0.1.0"}
@app.post("/api/v1/auth/register")
def register(x:Register):
    if not SECRET: raise HTTPException(503,"Server JWT_SECRET is not configured.")
    if os.getenv("REQUIRE_EMAIL_VERIFICATION", "false").lower() == "true" and not email_ready():
        raise HTTPException(503, "Email verification is required but SMTP is not configured.")
    salt=secrets.token_bytes(16);pw=hashlib.pbkdf2_hmac("sha256",x.password.encode(),salt,310000).hex()
    verified = 0 if os.getenv("REQUIRE_EMAIL_VERIFICATION", "false").lower() == "true" else 1
    try:
        with connect() as c:
            cur=c.execute("INSERT INTO users(id,email,name,salt,pwhash,created,email_verified) VALUES(?,?,?,?,?,?,?) RETURNING id",(secrets.randbits(53),x.email.lower(),x.display_name.strip(),salt.hex(),pw,datetime.now(timezone.utc).isoformat(),verified))
            uid=cur.fetchone()["id"]
    except Exception as exc:
        if isinstance(exc, sqlite3.IntegrityError) or getattr(exc, "sqlstate", None) == "23505":
            raise HTTPException(409,"Email already registered.")
        raise
    if os.getenv("REQUIRE_EMAIL_VERIFICATION", "false").lower() == "true":
        if not email_ready():
            raise HTTPException(503, "Email verification is required but SMTP is not configured.")
        send_verification(uid, x.email.lower())
        return {"verification_required": True, "message": "Check your email and verify your account before signing in."}
    return {"access_token":token(uid),"token_type":"bearer"}
FAILED={}
def throttle(email):
    recent=[t for t in FAILED.get(email,[]) if time.time()-t<300];FAILED[email]=recent
    if len(recent)>=5: raise HTTPException(429,"Too many failed attempts. Wait 5 minutes.")
    return recent
@app.post("/api/v1/auth/login")
def login(x:Login):
    recent=throttle(x.email.lower())
    with connect() as c: row=c.execute("SELECT * FROM users WHERE email=?",(x.email.lower(),)).fetchone()
    if not row: recent.append(time.time()); raise HTTPException(401,"Email or password is incorrect.")
    if os.getenv("REQUIRE_EMAIL_VERIFICATION", "false").lower() == "true" and not row["email_verified"]:
        raise HTTPException(403, "Verify your email address before signing in.")
    candidate=hashlib.pbkdf2_hmac("sha256",x.password.encode(),bytes.fromhex(row["salt"]),310000).hex()
    if not hmac.compare_digest(candidate,row["pwhash"]): recent.append(time.time()); raise HTTPException(401,"Email or password is incorrect.")
    return {"access_token":token(row["id"]),"token_type":"bearer"}
@app.get("/api/v1/auth/config")
def auth_config(): return {"google_client_id":GOOGLE_CLIENT_ID}
def verify_google(raw):
    from google.oauth2 import id_token
    from google.auth.transport import requests
    return id_token.verify_oauth2_token(raw,requests.Request(),GOOGLE_CLIENT_ID)
@app.post("/api/v1/auth/google")
def google_login(x:GoogleLogin):
    if not SECRET or not GOOGLE_CLIENT_ID: raise HTTPException(503,"Google sign-in is not configured on this server.")
    try:
        claims=verify_google(x.id_token)
        if claims.get("email_verified") is not True: raise ValueError()
        email=claims["email"].lower();mark="google:"+claims["sub"]
    except Exception: raise HTTPException(401,"Google sign-in could not be verified.")
    with connect() as c:
        row=c.execute("SELECT id FROM users WHERE pwhash=?",(mark,)).fetchone()
        if row: return {"access_token":token(row["id"]),"token_type":"bearer"}
        # Never auto-link: password registration does not prove who owns an email.
        if c.execute("SELECT 1 FROM users WHERE email=?",(email,)).fetchone(): raise HTTPException(409,"This email already has a password account. Sign in with the password.")
        cur=c.execute("INSERT INTO users(id,email,name,salt,pwhash,created,email_verified) VALUES(?,?,?,?,?,?,1) RETURNING id",(secrets.randbits(53),email,claims.get("name",email)[:80],"",mark,datetime.now(timezone.utc).isoformat()))
        uid=cur.fetchone()["id"]
    return {"access_token":token(uid),"token_type":"bearer"}
@app.get("/api/v1/progress")
def get_progress(uid:int=Depends(user_id)):
    with connect() as c: rows=c.execute("SELECT id,area,rating,note,created FROM progress WHERE user_id=? ORDER BY id DESC LIMIT 200",(uid,)).fetchall()
    return {"items":[{"id":r["id"],"area":r["area"],"rating":r["rating"],"note":r["note"],"created_at":r["created"]} for r in rows]}
@app.post("/api/v1/progress")
def add_progress(x:Entry,uid:int=Depends(user_id)):
    with connect() as c:
        cur=c.execute("INSERT INTO progress(user_id,area,rating,note,created) VALUES(?,?,?,?,?) RETURNING id",(uid,x.area,x.rating,x.note.strip(),datetime.now(timezone.utc).isoformat()))
        entry_id=cur.fetchone()["id"]
    return {"id":entry_id,"saved":True}
@app.get("/api/v1/progress/report")
def report(uid:int=Depends(user_id)):
    with connect() as c: rows=c.execute("SELECT area,rating FROM progress WHERE user_id=? ORDER BY id",(uid,)).fetchall()
    if not rows: return {"report":"No personal check-ins have been recorded yet."}
    groups={}
    for r in rows: groups.setdefault(r["area"],[]).append(r["rating"])
    lines=[f"Account history contains {len(rows)} personal check-ins."]
    for area,values in groups.items(): lines.append(f"{area}: {len(values)} entries; average self-rating {sum(values)/len(values):.1f}/5.")
    lines.append("This is a descriptive summary of user-entered records only. It does not measure clinical improvement, diagnose a condition or recommend treatment. Discuss care decisions with a qualified professional.")
    return {"report":"\n".join(lines)}
@app.post("/api/v1/assistant/chat")
async def chat(x:Chat,uid:int=Depends(user_id)):
    del uid
    instructions=("You are an educational assistant for patients and caregivers. Explain general neurological/developmental topics and help prepare questions for clinicians. Never diagnose, rule out a condition, prescribe or alter medication, or create an individualized treatment plan. Never infer a condition from camera data or behaviour checklists. For possible emergencies (first or prolonged seizure, breathing difficulty, sudden weakness, unresponsiveness, serious injury), advise immediate emergency medical care. Do not request identifying details. Be compassionate and concise.")
    if not API_KEY: return {"answer":"AI is not configured on this server. Please speak with a qualified healthcare professional about personal medical concerns. This assistant does not diagnose or prescribe."}
    try:
        from openai import AsyncOpenAI
        client=AsyncOpenAI(api_key=API_KEY)
        response=await client.responses.create(model=MODEL,instructions=instructions,input=x.message)
        return {"answer":response.output_text}
    except Exception: raise HTTPException(502,"AI assistant temporarily unavailable.")


# Cognitive training records. These are gameplay metrics, not clinical measurements.
with connect() as c:
    if USE_POSTGRES:
        c.execute("""
        CREATE TABLE IF NOT EXISTS game_sessions(
            id BIGSERIAL PRIMARY KEY,
            user_id INTEGER NOT NULL,
            game_id TEXT NOT NULL,
            score INTEGER NOT NULL CHECK(score BETWEEN 0 AND 100),
            correct INTEGER NOT NULL CHECK(correct >= 0),
            attempts INTEGER NOT NULL CHECK(attempts > 0),
            duration_seconds INTEGER NOT NULL CHECK(duration_seconds BETWEEN 1 AND 7200),
            details TEXT NOT NULL DEFAULT '{}',
            created TEXT NOT NULL
        )
    """)
    else:
        c.execute("""
        CREATE TABLE IF NOT EXISTS game_sessions(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            game_id TEXT NOT NULL,
            score INTEGER NOT NULL CHECK(score BETWEEN 0 AND 100),
            correct INTEGER NOT NULL CHECK(correct >= 0),
            attempts INTEGER NOT NULL CHECK(attempts > 0),
            duration_seconds INTEGER NOT NULL CHECK(duration_seconds BETWEEN 1 AND 7200),
            details TEXT NOT NULL DEFAULT '{}',
            created TEXT NOT NULL
        )
    """)
    c.execute("CREATE INDEX IF NOT EXISTS idx_game_sessions_user_created ON game_sessions(user_id, created DESC)")

GAME_CATALOG = {
    "memory": {"title": "Memory sequence", "domain": "Working memory"},
    "attention": {"title": "Visual attention", "domain": "Selective attention"},
    "pattern": {"title": "Pattern reasoning", "domain": "Pattern recognition"},
    "choice": {"title": "Response choice", "domain": "Decision response"},
}

class GameSession(BaseModel):
    game_id: str = Field(pattern="^(memory|attention|pattern|choice)$")
    score: int = Field(ge=0, le=100)
    correct: int = Field(ge=0, le=100)
    attempts: int = Field(gt=0, le=100)
    duration_seconds: int = Field(ge=1, le=7200)
    details: dict = Field(default_factory=dict)

@app.get("/api/v1/games/catalog")
def games_catalog():
    return {"items": [{"id": key, **value} for key, value in GAME_CATALOG.items()]}

@app.get("/api/v1/games/task")
def next_game_task(uid: int = Depends(user_id)):
    # Transparent, deterministic task assignment: recommend the least-played activity.
    # This is a bounded rules engine, not an autonomous clinical AI.
    with connect() as c:
        rows = c.execute(
            "SELECT game_id, COUNT(*) AS n FROM game_sessions WHERE user_id=? GROUP BY game_id",
            (uid,),
        ).fetchall()
    counts = {row["game_id"]: row["n"] for row in rows}
    game_id = min(GAME_CATALOG, key=lambda key: (counts.get(key, 0), key))
    title = GAME_CATALOG[game_id]["title"]
    return {
        "game_id": game_id,
        "title": title,
        "reason": "Suggested because this activity has the fewest recorded sessions in your account. You can choose any activity instead.",
        "assignment_type": "rules_based",
    }

@app.get("/api/v1/games/sessions")
def get_game_sessions(uid: int = Depends(user_id)):
    with connect() as c:
        rows = c.execute(
            "SELECT id, game_id, score, correct, attempts, duration_seconds, details, created "
            "FROM game_sessions WHERE user_id=? ORDER BY id DESC LIMIT 200",
            (uid,),
        ).fetchall()
    items = []
    for row in rows:
        items.append({
            "id": row["id"],
            "game_id": row["game_id"],
            "game_title": GAME_CATALOG[row["game_id"]]["title"],
            "score": row["score"],
            "correct": row["correct"],
            "attempts": row["attempts"],
            "duration_seconds": row["duration_seconds"],
            "details": json.loads(row["details"]),
            "created_at": row["created"],
        })
    return {"items": items}

@app.post("/api/v1/games/sessions")
def save_game_session(x: GameSession, uid: int = Depends(user_id)):
    if x.correct > x.attempts:
        raise HTTPException(422, "Correct responses cannot exceed attempts.")
    # Limit client-provided metadata size and persist only JSON data.
    details = json.dumps(x.details, separators=(",", ":"), ensure_ascii=False)
    if len(details) > 4000:
        raise HTTPException(413, "Session details are too large.")
    created = datetime.now(timezone.utc).isoformat()
    with connect() as c:
        cur = c.execute(
            "INSERT INTO game_sessions(user_id,game_id,score,correct,attempts,duration_seconds,details,created) "
            "VALUES(?,?,?,?,?,?,?,?) RETURNING id",
            (uid, x.game_id, x.score, x.correct, x.attempts, x.duration_seconds, details, created),
        )
        session_id = cur.fetchone()["id"]
    return {"id": session_id, "saved": True, "created_at": created}


# Schema migration: legacy accounts are considered verified; new registrations
# require verification only when REQUIRE_EMAIL_VERIFICATION=true.
with connect() as _db:
    if USE_POSTGRES:
        _db.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS email_verified INTEGER NOT NULL DEFAULT 1")
        _db.execute("""CREATE TABLE IF NOT EXISTS account_tokens(
        id BIGSERIAL PRIMARY KEY,
        user_id INTEGER NOT NULL,
        purpose TEXT NOT NULL,
        token_hash TEXT NOT NULL UNIQUE,
        expires_at TEXT NOT NULL,
        used_at TEXT,
        created_at TEXT NOT NULL
    )""")
    else:
        _columns = {row["name"] for row in _db.execute("PRAGMA table_info(users)").fetchall()}
        if "email_verified" not in _columns:
            _db.execute("ALTER TABLE users ADD COLUMN email_verified INTEGER NOT NULL DEFAULT 1")
        _db.execute("""CREATE TABLE IF NOT EXISTS account_tokens(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        purpose TEXT NOT NULL,
        token_hash TEXT NOT NULL UNIQUE,
        expires_at TEXT NOT NULL,
        used_at TEXT,
        created_at TEXT NOT NULL
    )""")
    _db.execute("CREATE INDEX IF NOT EXISTS idx_account_tokens_user_purpose ON account_tokens(user_id,purpose)")

import sys as _sys
_sys.modules.pop("email_auth", None)
from email_auth import email_ready, send_verification  # noqa: E402
_sys.modules.pop("game_agent", None)
import game_agent  # noqa: E402,F401
