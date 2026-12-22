import hashlib
import hmac
import os
import secrets
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException, Header
from pydantic import BaseModel, Field

router = APIRouter(prefix="/api/auth")
ROLES = {"student", "government", "institution", "admin"}

@contextmanager
def db():
    path = Path(os.getenv("AUTH_DB_PATH", "data/auth.sqlite3"))
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    try:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS accounts(id INTEGER PRIMARY KEY, email TEXT UNIQUE NOT NULL,
        salt TEXT NOT NULL, password TEXT NOT NULL, role TEXT NOT NULL, active INTEGER DEFAULT 1);
        CREATE TABLE IF NOT EXISTS planning_notes(
        account_id INTEGER NOT NULL REFERENCES accounts(id), portal TEXT NOT NULL,
        note TEXT NOT NULL, PRIMARY KEY(account_id,portal));
        CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY, account_id INTEGER NOT NULL, expires INTEGER NOT NULL);
        """)
        yield conn
        conn.commit()
    finally:
        conn.close()

def digest(password, salt):
    return hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=16384, r=8, p=1).hex()

class Credentials(BaseModel):
    model_config = {"extra":"forbid"}
    email: str = Field(pattern=r"^[^@[:space:]]+@[^@[:space:]]+\.[^@[:space:]]+$", min_length=5, max_length=254)
    password: str = Field(min_length=12, max_length=128)

class RoleUpdate(BaseModel):
    role: str

@router.post("/register", status_code=201)
def register(body: Credentials):
    email = body.email.strip().lower()
    if email.count("@") != 1 or "." not in email.split("@")[1]:
        raise HTTPException(422, "Invalid email")
    salt = secrets.token_hex(16)
    try:
        with db() as c:
            c.execute("INSERT INTO accounts(email,salt,password,role) VALUES(?,?,?,?)",
                      (email,salt,digest(body.password,salt),"student"))
    except sqlite3.IntegrityError:
        raise HTTPException(409, "Account already exists")
    return {"status":"registered"}

@router.post("/login")
def login(body: Credentials):
    with db() as c:
        row = c.execute("SELECT * FROM accounts WHERE email=?", (body.email.strip().lower(),)).fetchone()
        salt = row["salt"] if row else "0"*32
        valid = hmac.compare_digest(digest(body.password,salt), row["password"] if row else "0"*128)
        if not row or not valid or not row["active"]:
            raise HTTPException(401,"Invalid credentials")
        token = secrets.token_urlsafe(32)
        c.execute("DELETE FROM sessions WHERE expires <= ?",(int(time.time()),))
        c.execute("INSERT INTO sessions VALUES(?,?,?)",(hashlib.sha256(token.encode()).hexdigest(),row["id"],int(time.time())+3600))
        return {"token":token,"role":row["role"],"email":row["email"]}

def current_user(authorization: str = Header(default="")):
    if not authorization.startswith("Bearer "):
        raise HTTPException(401,"Authentication required")
    key = hashlib.sha256(authorization[7:].encode()).hexdigest()
    with db() as c:
        row = c.execute("SELECT a.id,a.email,a.role FROM accounts a JOIN sessions s ON s.account_id=a.id WHERE s.token=? AND s.expires>? AND a.active=1",(key,int(time.time()))).fetchone()
    if not row:
        raise HTTPException(401,"Session expired or invalid")
    return dict(row)

def admin_user(user=Depends(current_user)):
    if user["role"]!="admin":
        raise HTTPException(403,"Administrator required")
    return user

@router.get("/me")
def me(user=Depends(current_user)):
    return user

@router.get("/accounts")
def accounts(user=Depends(admin_user)):
    with db() as c:
        return [dict(r) for r in c.execute("SELECT id,email,role,active FROM accounts ORDER BY id")]

@router.patch("/accounts/{account_id}")
def update_role(account_id:int, body:RoleUpdate, user=Depends(admin_user)):
    if body.role not in ROLES or account_id==user["id"]:
        raise HTTPException(400,"Invalid role change")
    with db() as c:
        c.execute("BEGIN IMMEDIATE")
        if not c.execute("SELECT 1 FROM accounts WHERE id=? AND role='admin' AND active=1", (user["id"],)).fetchone():
            raise HTTPException(403, "Administrator required")
        if not c.execute("UPDATE accounts SET role=? WHERE id=?",(body.role,account_id)).rowcount:
            raise HTTPException(404,"Account not found")
        c.execute("DELETE FROM sessions WHERE account_id=?",(account_id,))
    return {"status":"updated"}

@router.post("/logout")
def logout(authorization: str = Header(default=""), user=Depends(current_user)):
    with db() as c:
        c.execute("DELETE FROM sessions WHERE token=?",(hashlib.sha256(authorization[7:].encode()).hexdigest(),))
    return {"status":"logged_out"}


class PlanningNote(BaseModel):
    note: str = Field(max_length=2000)


def planner(portal: str, user=Depends(current_user)):
    if portal not in {"government","institution"} or user["role"] not in {portal,"admin"}:
        raise HTTPException(403, "This planning workspace requires a matching role")
    return user


@router.get("/plans/{portal}")
def get_plan(portal: str, user=Depends(planner)):
    with db() as c:
        row=c.execute("SELECT note FROM planning_notes WHERE account_id=? AND portal=?",
                      (user["id"],portal)).fetchone()
        return {"note":row["note"] if row else ""}


@router.put("/plans/{portal}")
def save_plan(portal: str, body: PlanningNote, user=Depends(planner)):
    with db() as c:
        c.execute("""INSERT INTO planning_notes(account_id,portal,note) VALUES(?,?,?)
                     ON CONFLICT(account_id,portal) DO UPDATE SET note=excluded.note""",
                  (user["id"],portal,body.note))
    return {"status":"saved"}


def provision(credentials: Credentials):
    """Create a fresh account only, never elevate a pre-registered address."""
    salt = secrets.token_hex(16)
    with db() as c:
        c.execute("BEGIN IMMEDIATE")
        if c.execute("SELECT 1 FROM accounts WHERE role='admin'").fetchone():
            raise ValueError("An administrator already exists")
        c.execute("INSERT INTO accounts(email,salt,password,role) VALUES(?,?,?,'admin')",
                  (credentials.email.strip().lower(),salt,digest(credentials.password,salt)))


if __name__ == "__main__":
    from getpass import getpass
    try:
        provision(Credentials(email=input("New administrator email: "), password=getpass("Password (12+ characters): ")))
    except (ValueError, sqlite3.IntegrityError):
        raise SystemExit("Use a valid, unused address and password before any admin exists.")
