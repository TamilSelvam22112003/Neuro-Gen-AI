"""Email verification and password recovery.

Tokens are single-use, stored only as SHA-256 hashes, and expire. SMTP
credentials are read from the server environment and must never be shipped
inside the Android application.
"""
import hashlib
import os
import secrets
import smtplib
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from html import escape

from fastapi import APIRouter, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, EmailStr, Field

from app import app, connect

router = APIRouter(prefix="/api/v1/auth", tags=["account-security"])

def email_ready() -> bool:
    return all(os.getenv(k) for k in ("SMTP_HOST", "SMTP_USERNAME", "SMTP_PASSWORD", "SMTP_FROM", "PUBLIC_BASE_URL"))

def _send(to: str, subject: str, text_body: str, html_body: str):
    if not email_ready():
        raise HTTPException(503, "Email delivery is not configured on the server.")
    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = os.environ["SMTP_FROM"]
    message["To"] = to
    message.set_content(text_body)
    message.add_alternative(html_body, subtype="html")
    host = os.environ["SMTP_HOST"]
    port = int(os.getenv("SMTP_PORT", "587"))
    with smtplib.SMTP(host, port, timeout=15) as smtp:
        smtp.ehlo()
        if os.getenv("SMTP_STARTTLS", "true").lower() == "true":
            smtp.starttls()
            smtp.ehlo()
        smtp.login(os.environ["SMTP_USERNAME"], os.environ["SMTP_PASSWORD"])
        smtp.send_message(message)

def _issue(uid: int, purpose: str, lifetime_minutes: int) -> str:
    raw = secrets.token_urlsafe(32)
    digest = hashlib.sha256(raw.encode()).hexdigest()
    now = datetime.now(timezone.utc)
    with connect() as db:
        db.execute(
            "UPDATE account_tokens SET used_at=? WHERE user_id=? AND purpose=? AND used_at IS NULL",
            (now.isoformat(), uid, purpose),
        )
        db.execute(
            "INSERT INTO account_tokens(user_id,purpose,token_hash,expires_at,used_at,created_at) VALUES(?,?,?,?,NULL,?)",
            (uid, purpose, digest, (now + timedelta(minutes=lifetime_minutes)).isoformat(), now.isoformat()),
        )
    return raw

def send_verification(uid: int, email: str):
    raw = _issue(uid, "verify_email", 60)
    link = os.environ["PUBLIC_BASE_URL"].rstrip("/") + "/api/v1/auth/verify-email/confirm?token=" + raw
    _send(email, "Verify your Neuro-Gen AI email", f"Verify your email using this link: {link}\nThis link expires in 60 minutes.", f"<p>Verify your Neuro-Gen AI email.</p><p><a href=\"{escape(link)}\">Verify email address</a></p><p>This link expires in 60 minutes.</p>")

def _consume(raw: str, purpose: str):
    digest = hashlib.sha256(raw.encode()).hexdigest()
    now = datetime.now(timezone.utc).isoformat()
    with connect() as db:
        row = db.execute(
            "SELECT id,user_id,expires_at FROM account_tokens WHERE token_hash=? AND purpose=? AND used_at IS NULL",
            (digest, purpose),
        ).fetchone()
        if row is None or row["expires_at"] <= now:
            raise HTTPException(400, "This link is invalid or has expired. Request a new one.")
        db.execute("UPDATE account_tokens SET used_at=? WHERE id=?", (now, row["id"]))
    return int(row["user_id"])

class EmailRequest(BaseModel):
    email: EmailStr

class PasswordReset(BaseModel):
    token: str = Field(min_length=20, max_length=256)
    password: str = Field(min_length=10, max_length=128)

@app.post("/api/v1/auth/verify-email/request")
def request_verification(x: EmailRequest):
    if not email_ready():
        raise HTTPException(503, "Email delivery is not configured on the server.")
    with connect() as db:
        row = db.execute("SELECT id,email_verified FROM users WHERE email=?", (x.email.lower(),)).fetchone()
    if row and not row["email_verified"]:
        send_verification(int(row["id"]), x.email.lower())
    return {"message": "If this account needs verification, an email has been sent."}

@app.get("/api/v1/auth/verify-email/confirm", response_class=HTMLResponse)
def confirm_verification(token: str):
    uid = _consume(token, "verify_email")
    with connect() as db:
        db.execute("UPDATE users SET email_verified=1 WHERE id=?", (uid,))
    return HTMLResponse("<h2>Email verified</h2><p>Your Neuro-Gen AI account is verified. Return to the app and sign in.</p>")

@app.post("/api/v1/auth/password-reset/request")
def request_password_reset(x: EmailRequest):
    if not email_ready():
        raise HTTPException(503, "Email delivery is not configured on the server.")
    with connect() as db:
        row = db.execute("SELECT id FROM users WHERE email=?", (x.email.lower(),)).fetchone()
    if row:
        raw = _issue(int(row["id"]), "password_reset", 20)
        link = os.environ["PUBLIC_BASE_URL"].rstrip("/") + "/reset-password?token=" + raw
        _send(x.email.lower(), "Reset your Neuro-Gen AI password", f"Reset your password using this link: {link}\nThis link expires in 20 minutes. If you did not request this, ignore this email.", f"<p>A password reset was requested for your account.</p><p><a href=\"{escape(link)}\">Reset password</a></p><p>This link expires in 20 minutes. If you did not request this, ignore this email.</p>")
    return {"message": "If an account exists for this email, password reset instructions have been sent."}

@app.get("/reset-password", response_class=HTMLResponse)
def reset_password_page(token: str):
    safe_token = escape(token, quote=True)
    return HTMLResponse(f"""<!doctype html><html><head><meta name="viewport" content="width=device-width,initial-scale=1"><title>Reset password</title></head><body style="font:16px system-ui;max-width:420px;margin:48px auto;padding:16px"><h2>Reset your password</h2><p>Choose a new password (at least 10 characters).</p><form id="f"><input id="p" type="password" minlength="10" maxlength="128" required autocomplete="new-password" style="width:100%;padding:12px"><button style="margin-top:12px;padding:12px">Update password</button></form><p id="m"></p><script>document.getElementById('f').addEventListener('submit',async e=>{{e.preventDefault();const r=await fetch('/api/v1/auth/password-reset/confirm',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify({{token:'{safe_token}',password:document.getElementById('p').value}})}});const d=await r.json();document.getElementById('m').textContent=r.ok?'Password updated. Return to the app and sign in.':(d.detail||'Unable to reset password.')}})</script></body></html>""")

@app.post("/api/v1/auth/password-reset/confirm")
def confirm_password_reset(x: PasswordReset):
    uid = _consume(x.token, "password_reset")
    import hashlib as _hashlib
    import secrets as _secrets
    salt = _secrets.token_bytes(16)
    password_hash = _hashlib.pbkdf2_hmac("sha256", x.password.encode(), salt, 310000).hex()
    with connect() as db:
        db.execute("UPDATE users SET salt=?,pwhash=? WHERE id=?", (salt.hex(), password_hash, uid))
    return {"updated": True}

app.include_router(router)
