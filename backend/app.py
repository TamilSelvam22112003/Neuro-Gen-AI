"""Neuro-Gen AI prototype API. Not for production or clinical use."""
import hashlib, hmac, json, os, secrets, sqlite3, time
from base64 import urlsafe_b64encode, urlsafe_b64decode
from datetime import datetime, timezone
from pathlib import Path
from fastapi import FastAPI, Depends, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr, Field

DB=Path(os.getenv("DATABASE_PATH","neuro_gen_ai.sqlite3"))
SECRET=os.getenv("JWT_SECRET","")
API_KEY=os.getenv("OPENAI_API_KEY","")
MODEL=os.getenv("OPENAI_MODEL","gpt-4.1-mini")
GOOGLE_CLIENT_ID=os.getenv("GOOGLE_CLIENT_ID","")
app=FastAPI(title="Neuro-Gen AI API",version="0.1.0")
app.add_middleware(CORSMiddleware,allow_origins=os.getenv("CORS_ORIGINS","*").split(","),allow_methods=["GET","POST"],allow_headers=["*"])

def connect():
    c=sqlite3.connect(DB);c.row_factory=sqlite3.Row;return c
with connect() as c:
    c.execute("CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY,email TEXT UNIQUE NOT NULL,name TEXT NOT NULL,salt TEXT NOT NULL,pwhash TEXT NOT NULL,created TEXT NOT NULL)")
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
    salt=secrets.token_bytes(16);pw=hashlib.pbkdf2_hmac("sha256",x.password.encode(),salt,310000).hex()
    try:
        with connect() as c:
            cur=c.execute("INSERT INTO users(id,email,name,salt,pwhash,created) VALUES(?,?,?,?,?,?)",(secrets.randbits(53),x.email.lower(),x.display_name.strip(),salt.hex(),pw,datetime.now(timezone.utc).isoformat()))
            uid=cur.lastrowid
    except sqlite3.IntegrityError: raise HTTPException(409,"Email already registered.")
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
        cur=c.execute("INSERT INTO users(id,email,name,salt,pwhash,created) VALUES(?,?,?,?,?,?)",(secrets.randbits(53),email,claims.get("name",email)[:80],"",mark,datetime.now(timezone.utc).isoformat()))
    return {"access_token":token(cur.lastrowid),"token_type":"bearer"}
@app.get("/api/v1/progress")
def get_progress(uid:int=Depends(user_id)):
    with connect() as c: rows=c.execute("SELECT id,area,rating,note,created FROM progress WHERE user_id=? ORDER BY id DESC LIMIT 200",(uid,)).fetchall()
    return {"items":[{"id":r["id"],"area":r["area"],"rating":r["rating"],"note":r["note"],"created_at":r["created"]} for r in rows]}
@app.post("/api/v1/progress")
def add_progress(x:Entry,uid:int=Depends(user_id)):
    with connect() as c:
        cur=c.execute("INSERT INTO progress(user_id,area,rating,note,created) VALUES(?,?,?,?,?)",(uid,x.area,x.rating,x.note.strip(),datetime.now(timezone.utc).isoformat()))
    return {"id":cur.lastrowid,"saved":True}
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
