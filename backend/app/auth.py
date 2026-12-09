"""SQLite accounts, revocable sessions, and resource ownership."""
import hashlib
import hmac
import json
import os
from pathlib import Path
import re
import secrets
import sqlite3
import time
from contextlib import contextmanager, closing

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[1] / ".env")

DB_PATH = Path(os.environ.get("AUTH_DB_PATH", Path(os.getenv("SLCM_DATA_DIR", Path(__file__).resolve().parents[1])) / "accounts.sqlite3"))
COOKIE = "rag_session"
TTL = 7 * 24 * 3600
router = APIRouter()

@contextmanager
def database():
    with closing(sqlite3.connect(DB_PATH, timeout=30)) as db, db:
        db.execute("PRAGMA foreign_keys=ON")
        db.executescript('''
        CREATE TABLE IF NOT EXISTS attempts (client TEXT NOT NULL, at REAL NOT NULL);
        CREATE TABLE IF NOT EXISTS users (id TEXT PRIMARY KEY, password TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS profiles (user_id TEXT PRIMARY KEY REFERENCES users(id), name TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS sessions (token TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES users(id), expires REAL NOT NULL);
        CREATE TABLE IF NOT EXISTS resources (kind TEXT NOT NULL, id TEXT NOT NULL, user_id TEXT NOT NULL REFERENCES users(id), PRIMARY KEY(kind,id));
        CREATE TABLE IF NOT EXISTS saved (user_id TEXT NOT NULL REFERENCES users(id), key TEXT NOT NULL, value TEXT NOT NULL, PRIMARY KEY(user_id,key));
        ''')
        yield db


def password_hash(password, salt=None):
    salt = salt or secrets.token_hex(16)
    digest = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=16384, r=8, p=1).hex()
    return salt + ":" + digest


def current_user(request: Request):
    token = request.cookies.get(COOKIE, "")
    with database() as db:
        row = db.execute("SELECT user_id FROM sessions WHERE token=? AND expires>?", (hashlib.sha256(token.encode()).hexdigest(), time.time())).fetchone()
    if not row:
        raise HTTPException(401, "Please log in.")
    if request.headers.get("X-User-ID", row[0]) != row[0]:
        raise HTTPException(401, "Account changed. Please log in again.")
    return row[0]


def owned_ids(user, kind="document"):
    with database() as db:
        return [r[0] for r in db.execute("SELECT id FROM resources WHERE user_id=? AND kind=?", (user, kind))]


def require_owner(user, kind, key):
    with database() as db:
        found = db.execute("SELECT 1 FROM resources WHERE user_id=? AND kind=? AND id=?", (user, kind, str(key))).fetchone()
    if not found:
        raise HTTPException(404, "Content not found.")


def claim(user, kind, key):
    with database() as db:
        db.execute("INSERT OR IGNORE INTO resources VALUES (?,?,?)", (kind, str(key), user))
        require = db.execute("SELECT user_id FROM resources WHERE kind=? AND id=?", (kind, str(key))).fetchone()
        if require[0] != user:
            raise HTTPException(404, "Content not found.")


class Credentials(BaseModel):
    user_id: str = Field(min_length=3, max_length=64)
    password: str = Field(min_length=10, max_length=128)


class Profile(BaseModel):
    name: str = Field(min_length=1, max_length=80)


class Registration(Credentials, Profile):
    confirm_password: str = Field(min_length=10, max_length=128)


def display_name(name):
    if not name.strip():
        raise HTTPException(400, "Enter your name.")
    return name.strip()


def limit_auth(request):
    client = request.client.host if request.client else "unknown"
    now = time.time()
    with database() as db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("DELETE FROM attempts WHERE at<?", (now-300,))
        count = db.execute("SELECT count(*) FROM attempts WHERE client=?", (client,)).fetchone()[0]
        if count >= 20:
            raise HTTPException(429, "Too many sign-in attempts. Try again in five minutes.")
        db.execute("INSERT INTO attempts VALUES (?,?)", (client, now))


def issue_session(db, user, request, response):
    previous = request.cookies.get(COOKIE, "")
    db.execute("DELETE FROM sessions WHERE token=? OR expires<=?", (hashlib.sha256(previous.encode()).hexdigest(), time.time()))
    token = secrets.token_urlsafe(32)
    db.execute("INSERT INTO sessions VALUES (?,?,?)", (hashlib.sha256(token.encode()).hexdigest(), user, time.time()+TTL))
    response.set_cookie(COOKIE, token, httponly=True, secure=os.environ.get("COOKIE_SECURE", "false").lower()=="true", samesite="strict", max_age=TTL)
    return {"user_id": user}


@router.post("/auth/register")
def register(body: Registration, request: Request, response: Response):
    limit_auth(request)
    user = body.user_id.strip().lower()
    if not re.fullmatch(r"[a-z0-9_.-]{3,64}", user):
        raise HTTPException(400, "Use 3–64 letters, numbers, dots, underscores or hyphens for your ID.")
    name = display_name(body.name)
    if body.password != body.confirm_password:
        raise HTTPException(400, "Passwords do not match.")
    hashed = password_hash(body.password)
    with database() as db:
        try:
            db.execute("INSERT INTO users VALUES (?,?)", (user, hashed))
        except sqlite3.IntegrityError:
            raise HTTPException(409, "That registration number is already registered.")
        db.execute("INSERT INTO profiles VALUES (?,?)", (user, name))
        return issue_session(db, user, request, response)


@router.post("/auth/login")
def login(body: Credentials, request: Request, response: Response):
    limit_auth(request)
    user = body.user_id.strip().lower()
    with database() as db:
        row = db.execute("SELECT password FROM users WHERE id=?", (user,)).fetchone()
        stored = row[0] if row else "00"*16 + ":" + "00"*64
        actual = password_hash(body.password, stored.split(":")[0])
        if not hmac.compare_digest(stored, actual):
            raise HTTPException(401, "Invalid user ID or password.")
        return issue_session(db, user, request, response)


@router.get("/auth/me")
def me(user=Depends(current_user)):
    with database() as db:
        row = db.execute("SELECT name FROM profiles WHERE user_id=?", (user,)).fetchone()
    return {"user_id": user, "name": row[0] if row else None}


@router.put("/auth/profile")
def update_profile(body: Profile, user=Depends(current_user)):
    name = display_name(body.name)
    with database() as db:
        db.execute("INSERT INTO profiles VALUES (?,?) ON CONFLICT(user_id) DO UPDATE SET name=excluded.name", (user, name))
    return {"name": name}


@router.post("/auth/logout")
def logout(request: Request, response: Response):
    with database() as db:
        db.execute("DELETE FROM sessions WHERE token=?", (hashlib.sha256(request.cookies.get(COOKIE, "").encode()).hexdigest(),))
    response.delete_cookie(COOKIE)
    return {"ok": True}


KEYS = {"studyPanels", "subjects", "locations", "subjectLabels", "plans", "sessions", "reviews", "planFiles"}

@router.get("/workspace")
def workspace(user=Depends(current_user)):
    with database() as db:
        return {r[0]: json.loads(r[1]) for r in db.execute("SELECT key,value FROM saved WHERE user_id=?", (user,))}


@router.put("/workspace/{key}")
def save_workspace(key: str, body: dict, user=Depends(current_user)):
    if key not in KEYS or "value" not in body:
        raise HTTPException(400, "Invalid workspace field.")
    value = json.dumps(body["value"])
    if len(value.encode()) > 5 * 1024 * 1024:
        raise HTTPException(413, "Saved content is too large.")
    with database() as db:
        db.execute("INSERT INTO saved VALUES (?,?,?) ON CONFLICT(user_id,key) DO UPDATE SET value=excluded.value", (user, key, value))
    return {"ok": True}
