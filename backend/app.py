"""Neuro-Gen AI API. Prototype only; not for clinical or production use without review."""
import hashlib
import hmac
import json
import os
import secrets
import sqlite3
import time
from base64 import urlsafe_b64encode, urlsafe_b64decode
from datetime import datetime, timezone
from pathlib import Path

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr, Field

APP_ENV = os.getenv("APP_ENV", "development").lower()
DB = Path(os.getenv("DATABASE_PATH", "neuro_gen_ai.sqlite3"))
SECRET = os.getenv("JWT_SECRET", "")
API_KEY = os.getenv("OPENAI_API_KEY", "")
MODEL = os.getenv("OPENAI_MODEL", "gpt-4.1-mini")

if APP_ENV == "production" and len(SECRET.encode()) < 32:
    raise RuntimeError("Production requires JWT_SECRET containing at least 32 random bytes.")

app = FastAPI(
    title="Neuro-Gen AI API",
    version="0.2.0",
    docs_url=None if APP_ENV == "production" else "/docs",
    redoc_url=None if APP_ENV == "production" else "/redoc",
)

# Native Android clients do not require browser CORS. Only enable explicit origins
# when a separately deployed browser client is configured.
cors_origins = [x.strip() for x in os.getenv("CORS_ORIGINS", "").split(",") if x.strip()]
if cors_origins:
    if "*" in cors_origins:
        raise RuntimeError("Wildcard CORS is not permitted; configure explicit origins.")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=cors_origins,
        allow_methods=["GET", "POST", "DELETE"],
        allow_headers=["Authorization", "Content-Type"],
        allow_credentials=False,
    )


def connect():
    DB.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DB, timeout=10)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys=ON")
    return connection


def init_db():
    with connect() as connection:
        connection.execute(
            """CREATE TABLE IF NOT EXISTS users(
                id INTEGER PRIMARY KEY,
                email TEXT UNIQUE NOT NULL,
                name TEXT NOT NULL,
                salt TEXT NOT NULL,
                pwhash TEXT NOT NULL,
                created TEXT NOT NULL
            )"""
        )
        connection.execute(
            """CREATE TABLE IF NOT EXISTS progress(
                id INTEGER PRIMARY KEY,
                user_id INTEGER NOT NULL,
                area TEXT NOT NULL,
                rating INTEGER NOT NULL,
                note TEXT NOT NULL,
                created TEXT NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
            )"""
        )


init_db()


def b64(value: bytes) -> str:
    return urlsafe_b64encode(value).decode().rstrip("=")


def token(uid: int) -> str:
    if len(SECRET.encode()) < 32:
        raise HTTPException(503, "Server authentication is not configured securely.")
    header = b64(b'{"alg":"HS256","typ":"JWT"}')
    payload = b64(
        json.dumps(
            {
                "sub": str(uid),
                "iat": int(time.time()),
                "exp": int(time.time()) + 86400,
                "iss": "neuro-gen-ai-api",
            },
            separators=(",", ":"),
        ).encode()
    )
    body = header + "." + payload
    signature = b64(hmac.new(SECRET.encode(), body.encode(), hashlib.sha256).digest())
    return body + "." + signature


def user_id(authorization: str | None = Header(default=None)):
    try:
        scheme, raw = authorization.split(" ", 1)
        if scheme.lower() != "bearer":
            raise ValueError()
        header, payload, signature = raw.split(".")
        header_data = json.loads(urlsafe_b64decode(header + "=" * (-len(header) % 4)))
        if header_data.get("alg") != "HS256":
            raise ValueError()
        body = header + "." + payload
        expected = b64(hmac.new(SECRET.encode(), body.encode(), hashlib.sha256).digest())
        claims = json.loads(urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
        if (
            len(SECRET.encode()) < 32
            or not hmac.compare_digest(signature, expected)
            or int(claims["exp"]) < int(time.time())
            or claims.get("iss") != "neuro-gen-ai-api"
        ):
            raise ValueError()
        uid = int(claims["sub"])
        with connect() as connection:
            exists = connection.execute("SELECT 1 FROM users WHERE id=?", (uid,)).fetchone()
        if not exists:
            raise ValueError()
        return uid
    except Exception:
        raise HTTPException(401, "Sign in required or session expired.")


class Register(BaseModel):
    email: EmailStr
    password: str = Field(min_length=10, max_length=128)
    display_name: str = Field(min_length=1, max_length=80)


class Login(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class Entry(BaseModel):
    area: str = Field(min_length=2, max_length=60)
    rating: int = Field(ge=1, le=5)
    note: str = Field(default="", max_length=1000)


class Chat(BaseModel):
    message: str = Field(min_length=2, max_length=3000)


@app.get("/health")
def health():
    return {"status": "ok", "service": "neuro-gen-ai-api", "version": "0.2.0"}


@app.post("/api/v1/auth/register")
def register(data: Register):
    if len(SECRET.encode()) < 32:
        raise HTTPException(503, "Server authentication is not configured securely.")
    salt = secrets.token_bytes(16)
    password_hash = hashlib.pbkdf2_hmac(
        "sha256", data.password.encode(), salt, 310000
    ).hex()
    try:
        with connect() as connection:
            cursor = connection.execute(
                "INSERT INTO users(email,name,salt,pwhash,created) VALUES(?,?,?,?,?)",
                (
                    data.email.lower(),
                    data.display_name.strip(),
                    salt.hex(),
                    password_hash,
                    datetime.now(timezone.utc).isoformat(),
                ),
            )
            uid = cursor.lastrowid
    except sqlite3.IntegrityError:
        raise HTTPException(409, "Email already registered.")
    return {"access_token": token(uid), "token_type": "bearer"}


@app.post("/api/v1/auth/login")
def login(data: Login):
    with connect() as connection:
        row = connection.execute(
            "SELECT * FROM users WHERE email=?", (data.email.lower(),)
        ).fetchone()
    if not row:
        raise HTTPException(401, "Email or password is incorrect.")
    candidate = hashlib.pbkdf2_hmac(
        "sha256", data.password.encode(), bytes.fromhex(row["salt"]), 310000
    ).hex()
    if not hmac.compare_digest(candidate, row["pwhash"]):
        raise HTTPException(401, "Email or password is incorrect.")
    return {"access_token": token(row["id"]), "token_type": "bearer"}


@app.get("/api/v1/progress")
def get_progress(uid: int = Depends(user_id)):
    with connect() as connection:
        rows = connection.execute(
            "SELECT id,area,rating,note,created FROM progress WHERE user_id=? ORDER BY id DESC LIMIT 200",
            (uid,),
        ).fetchall()
    return {
        "items": [
            {
                "id": row["id"],
                "area": row["area"],
                "rating": row["rating"],
                "note": row["note"],
                "created_at": row["created"],
            }
            for row in rows
        ]
    }


@app.post("/api/v1/progress")
def add_progress(data: Entry, uid: int = Depends(user_id)):
    with connect() as connection:
        cursor = connection.execute(
            "INSERT INTO progress(user_id,area,rating,note,created) VALUES(?,?,?,?,?)",
            (
                uid,
                data.area,
                data.rating,
                data.note.strip(),
                datetime.now(timezone.utc).isoformat(),
            ),
        )
    return {"id": cursor.lastrowid, "saved": True}


@app.get("/api/v1/progress/report")
def report(uid: int = Depends(user_id)):
    with connect() as connection:
        rows = connection.execute(
            "SELECT area,rating FROM progress WHERE user_id=? ORDER BY id", (uid,)
        ).fetchall()
    if not rows:
        return {"report": "No personal check-ins have been recorded yet."}
    groups = {}
    for row in rows:
        groups.setdefault(row["area"], []).append(row["rating"])
    lines = [f"Account history contains {len(rows)} personal check-ins."]
    for area, values in groups.items():
        lines.append(
            f"{area}: {len(values)} entries; average self-rating {sum(values)/len(values):.1f}/5."
        )
    lines.append(
        "This is a descriptive summary of user-entered records only. It does not measure clinical improvement, diagnose a condition or recommend treatment. Discuss care decisions with a qualified professional."
    )
    return {"report": "\n".join(lines)}


@app.delete("/api/v1/account")
def delete_account(uid: int = Depends(user_id)):
    # Explicit deletion is provided for the local account and journal rows.
    # Hosting backups and third-party processor retention need separate policies.
    with connect() as connection:
        connection.execute("DELETE FROM progress WHERE user_id=?", (uid,))
        connection.execute("DELETE FROM users WHERE id=?", (uid,))
    return {"deleted": True}


@app.post("/api/v1/assistant/chat")
async def chat(data: Chat, uid: int = Depends(user_id)):
    del uid
    instructions = (
        "You are an educational assistant for patients and caregivers. Explain general "
        "neurological/developmental topics and help prepare questions for clinicians. "
        "Never diagnose, rule out a condition, prescribe or alter medication, or create "
        "an individualized treatment plan. Never infer a condition from camera data or "
        "behaviour checklists. For possible emergencies (first or prolonged seizure, "
        "breathing difficulty, sudden weakness, unresponsiveness, serious injury), advise "
        "immediate emergency medical care. Do not request identifying details. Be "
        "compassionate and concise."
    )
    if not API_KEY:
        return {
            "answer": "AI is not configured on this server. Please speak with a qualified "
            "healthcare professional about personal medical concerns. This assistant "
            "does not diagnose or prescribe."
        }
    try:
        from openai import AsyncOpenAI

        client = AsyncOpenAI(api_key=API_KEY, timeout=25.0, max_retries=1)
        response = await client.responses.create(
            model=MODEL, instructions=instructions, input=data.message
        )
        return {"answer": response.output_text}
    except Exception:
        raise HTTPException(502, "AI assistant temporarily unavailable.")
