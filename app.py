import argparse
import getpass
import hashlib
import secrets
from html import escape

import psycopg
from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.security import HTTPBasic

app = FastAPI(title="VV1", docs_url=None, redoc_url=None)
roles = dict(admin="Адміністратор", designer="Методист", researcher="Дослідник",
             teacher="Викладач", learner="Слухач", expert="Експерт",
             arbiter="Арбітр", auditor="Аудитор")


def digest(password, salt):
    return hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt),
                          n=32768, r=8, p=1, maxmem=67108864).hex()


def manage():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["create", "grant", "revoke", "disable", "password"])
    parser.add_argument("login")
    parser.add_argument("study", nargs="?")
    parser.add_argument("role", nargs="?", choices=roles)
    a = parser.parse_args()
    if not a.login.isascii() or ":" in a.login or not a.login.strip():
        parser.error("Use an ASCII login without colon")
    with psycopg.connect() as db:
        sid = None
        if a.action in ("create", "password"):
            pw = getpass.getpass()
            if len(pw) < 12 or not pw.isascii() or pw != getpass.getpass("Repeat: "):
                parser.error("Use matching ASCII passwords of at least 12 characters")
            salt = secrets.token_hex(16)
            key = salt + ":" + digest(pw, salt)
            if a.action == "create":
                db.execute("INSERT INTO account(login,secret) VALUES(%s,%s)", (a.login,key))
            elif not db.execute("UPDATE account SET secret=%s WHERE login=%s",(key,a.login)).rowcount:
                parser.error("Unknown login")
        elif a.action == "disable":
            if not db.execute("UPDATE account SET enabled=false WHERE login=%s",(a.login,)).rowcount:
                parser.error("Unknown login")
        else:
            if not a.study or not a.role:
                parser.error("Supply study and role")
            if a.action == "grant":
                db.execute("INSERT INTO study(name) VALUES(%s) ON CONFLICT DO NOTHING",(a.study,))
            row = db.execute("SELECT a.id,s.id FROM account a,study s WHERE login=%s AND name=%s",
                             (a.login,a.study)).fetchone()
            if not row:
                parser.error("Unknown account or study")
            uid,sid = row
            if a.action == "grant":
                db.execute("SELECT id FROM account WHERE id=%s FOR UPDATE",(uid,))
                existing = {r[0] for r in db.execute("SELECT role FROM membership WHERE person=%s",(uid,))}
                if len(existing | {a.role}) > 1 and "admin" in existing | {a.role}:
                    parser.error("Separate technical account required")
                db.execute("INSERT INTO membership VALUES(%s,%s,%s) ON CONFLICT DO NOTHING",(uid,sid,a.role))
            else:
                db.execute("DELETE FROM membership WHERE person=%s AND study=%s AND role=%s",(uid,sid,a.role))
        db.execute("INSERT INTO audit_event(actor,study,action) VALUES(current_user,%s,%s)",
                   (sid, f"{a.action} {a.login} {a.role or ''}"))


def identity(credentials=Depends(HTTPBasic())):
    with psycopg.connect() as db:
        row = db.execute("SELECT id,secret FROM account WHERE login=%s AND enabled",
                         (credentials.username,)).fetchone()
        salt,key = row[1].split(":") if row else ("00"*16,"")
        if not secrets.compare_digest(digest(credentials.password,salt),key):
            raise HTTPException(401, headers={"WWW-Authenticate":"Basic"})
        return list(db.execute("SELECT s.id,s.name,m.role FROM membership m JOIN study s ON s.id=m.study WHERE person=%s ORDER BY s.name,m.role",(row[0],)))


@app.get("/health")
def health():
    try:
        with psycopg.connect(connect_timeout=3) as db:
            if db.execute("SELECT version_num FROM alembic_version").fetchone()==("001",):
                return {"status":"ok","schema":"001"}
    except psycopg.Error:
        pass
    raise HTTPException(503,"Перевірте PostgreSQL і міграції")


@app.get("/",response_class=HTMLResponse)
def home(access=Depends(identity)):
    cards = ""
    for sid,name,role in access:
        link = f'<a href="/audit/{sid}">Журнал доступу</a>' if role in ("admin","auditor") else ""
        cards += f"<article>{escape(name)} · {roles[role]} {link}</article>"
    return HTMLResponse("""<html lang="uk"><meta charset=utf-8><meta name="viewport" content="width=device-width,initial-scale=1"><title>VV1</title>
    <style>body{max-width:760px;margin:8vh auto;padding:16px;background:#eff4f2;color:#163733;font:18px system-ui}article{background:white;padding:22px;margin:12px 0;border-left:5px solid teal}a{color:#006864}</style>
    VV1 / S1<h1>Мої дослідження</h1>Експеримент не запущено.""" +
    (cards or "<p>Немає призначених ролей.</p>"),headers={"Cache-Control":"no-store"})


@app.get("/audit/{study}")
def audit(study:str,access=Depends(identity)):
    if not any(str(s)==study and r in ("admin","auditor") for s,_,r in access):
        raise HTTPException(403)
    with psycopg.connect() as db:
        return list(db.execute("SELECT at,actor,action FROM audit_event WHERE study=%s ORDER BY at DESC LIMIT 100",(study,)))


if __name__ == "__main__":
    manage()
