import json, os, subprocess, tempfile
from unittest.mock import patch
from fastapi.testclient import TestClient
import app

assert not json.load(open("experiments/manifest.json"))["execution_enabled"]
assert all(f"H{i}" in open("docs/S0.md").read() for i in range(1,6))
name="vvcheck_"+os.urandom(5).hex()
def run(*args):
    subprocess.run(args,check=True)
run("createdb",name)
os.environ["PGDATABASE"]=name
copy=name+"_copy"
def manage(*args):
    with patch("sys.argv",["app",*args]),patch("getpass.getpass",return_value="synthetic-only"):
        app.manage()
client=TestClient(app.app)
auth=("tester","synthetic-only")
try:
    run("alembic","upgrade","head")
    run("alembic","downgrade","base")
    run("alembic","upgrade","head")
    manage("create","tester")
    manage("grant","tester","A","auditor")
    manage("grant","tester","B","learner")
    with app.psycopg.connect() as db:
        ids=dict(db.execute("select name,id from study").fetchall())
    def verify():
        assert client.get("/health").status_code==200
        assert client.get("/").status_code==401
        assert client.get("/",auth=("tester","wrong")).status_code==401
        assert "Аудитор" in client.get("/",auth=auth).text
        assert client.get("/audit/"+str(ids["A"]),auth=auth).json()[0][2]=="grant tester auditor"
        assert client.get("/audit/"+str(ids["B"]),auth=auth).status_code==403
    verify()
    with tempfile.TemporaryDirectory() as d:
        run("bash","db.sh","backup",d+"/b")
        run("bash","db.sh","restore",d+"/b",copy)
        try:
            os.environ["PGDATABASE"]=copy
            verify()
            manage("disable","tester")
            assert client.get("/",auth=auth).status_code==401
        finally:
            run("dropdb",copy)
finally:
    run("dropdb",name)
print("S0/S1 OK")
