import json
import os
import time
from pathlib import Path

from argon2 import PasswordHasher
from botocore.exceptions import BotoCoreError, ClientError
from psycopg import sql

from store import BUCKET, connect, digest, storage


def seed_users(db):
    if os.getenv("S3_BUCKET"):
        users = json.loads(os.environ["PREVIEW_USERS"])
        roles = {"Viewer", "Editor", "Admin"}
        if (not users or any(u["tenant"] not in {"A", "B"} or u["role"] not in roles
                             or len(u["password"]) < 24 for u in users)
                or len({u["password"] for u in users}) != len(users)):
            raise ValueError("Invalid preview user configuration")
        records = [(u["tenant"], u["username"], u["password"], u["role"]) for u in users]
    else:
        records = [(tenant, f"{tenant.lower()}-{role.lower()}", os.environ["LAB_PASSWORD"], role)
                   for tenant in ("A", "B") for role in ("Viewer", "Editor", "Admin")]
    for tenant, username, password, role in records:
        db.execute("INSERT INTO users (tenant_id, username, password_hash, role) VALUES (%s,%s,%s,%s)",
                   (tenant, username, PasswordHasher().hash(password), role))
    if not os.getenv("S3_BUCKET"):
        for tenant in ("A", "B"):
            db.execute("INSERT INTO invites VALUES (%s,%s)",
                       (digest(os.environ[f"LAB_INVITE_{tenant}"]), tenant))


with connect("postgres") as db:
    db.execute("SELECT pg_advisory_xact_lock(482711)")
    db.execute("CREATE TABLE IF NOT EXISTS schema_migrations (name text PRIMARY KEY)")
    for role, name in (("lab_app", "APP_DB_PASSWORD"), ("lab_auth", "AUTH_DB_PASSWORD")):
        if not db.execute("SELECT 1 FROM pg_roles WHERE rolname = %s", (role,)).fetchone():
            db.execute(sql.SQL("CREATE ROLE {} LOGIN PASSWORD {}").format(
                sql.Identifier(role), sql.Literal(os.environ[name])))
    for migration in sorted(Path("migrations").glob("*.sql")):
        if db.execute("INSERT INTO schema_migrations VALUES (%s) ON CONFLICT DO NOTHING RETURNING name",
                      (migration.name,)).fetchone():
            db.execute(migration.read_text(encoding="utf-8"))
    if db.execute("INSERT INTO tenants VALUES ('A'), ('B') ON CONFLICT DO NOTHING RETURNING id").fetchall():
        seed_users(db)

client = storage()
for attempt in range(20):
    try:
        if os.getenv("S3_BUCKET"):
            client.head_bucket(Bucket=BUCKET)
        elif not any(b["Name"] == BUCKET for b in client.list_buckets()["Buckets"]):
            client.create_bucket(Bucket=BUCKET)
        break
    except (ClientError, BotoCoreError):
        if attempt == 19:
            raise
        time.sleep(2)
