import os
import secrets
from typing import Annotated

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import APIRouter, Cookie, HTTPException, Response
from pydantic import BaseModel, ConfigDict, StringConstraints

from store import connect, digest

router = APIRouter(prefix="/api/auth")
hasher = PasswordHasher()
dummy_hash = hasher.hash(secrets.token_urlsafe(32))
cookie_name = "lab_session"


class Credentials(BaseModel):
    model_config = ConfigDict(extra="forbid")
    username: Annotated[str, StringConstraints(pattern=r"^[a-z0-9-]{3,40}$")]
    password: Annotated[str, StringConstraints(min_length=12, max_length=128)]


class Registration(Credentials):
    invite: Annotated[str, StringConstraints(min_length=16, max_length=128)]


def current_user(lab_session: Annotated[str | None, Cookie()] = None):
    if not lab_session or len(lab_session) != 43:
        raise HTTPException(401, "Sign in required")
    with connect("lab_auth") as db:
        user = db.execute(
            """SELECT u.id, u.tenant_id, u.role, u.username FROM users u
               JOIN sessions s ON s.user_id = u.id
               WHERE s.hash = %s AND s.expires_at > now()""",
            (digest(lab_session),),
        ).fetchone()
    if user is None:
        raise HTTPException(401, "Sign in required")
    return user


@router.post("/register", status_code=202)
def register(body: Registration):
    with connect("lab_auth") as db:
        # The fixed bucket bounds expensive registration attempts across the local instance.
        if not consume_attempt(db, "registration", 30):
            raise HTTPException(429, "Try again later")
    password_hash = hasher.hash(body.password)
    with connect("lab_auth") as db:
        invite = db.execute("DELETE FROM invites WHERE hash = %s RETURNING tenant_id",
                            (digest(body.invite),)).fetchone()
        if invite:
            db.execute(
                """INSERT INTO users (tenant_id, username, password_hash, role)
                   VALUES (%s,%s,%s,'Viewer') ON CONFLICT (username) DO NOTHING""",
                (invite["tenant_id"], body.username, password_hash),
            )
    return {"message": "登録情報を受け付けました。ログインしてください。"}


def consume_attempt(db, bucket, limit):
    row = db.execute(
        """INSERT INTO login_limits VALUES (%s, now(), 1)
           ON CONFLICT (bucket) DO UPDATE SET
             attempts = CASE WHEN login_limits.started_at < now() - interval '1 minute'
                             THEN 1 ELSE login_limits.attempts + 1 END,
             started_at = CASE WHEN login_limits.started_at < now() - interval '1 minute'
                               THEN now() ELSE login_limits.started_at END
           WHERE login_limits.attempts < %s OR login_limits.started_at < now() - interval '1 minute'
           RETURNING attempts""",
        (bucket, limit),
    ).fetchone()
    return row is not None


@router.post("/login")
def login(body: Credentials, response: Response,
          lab_session: Annotated[str | None, Cookie()] = None):
    with connect("lab_auth") as db:
        permitted = consume_attempt(db, "login", 60)
        if permitted:
            db.execute("DELETE FROM login_limits WHERE started_at < now() - interval '1 day'")
            permitted = consume_attempt(db, f"user:{digest(body.username)}", 8)
    if not permitted:
        raise HTTPException(429, "Try again later")
    token = secrets.token_urlsafe(32)
    with connect("lab_auth") as db:
        user = db.execute("SELECT id, password_hash FROM users WHERE username = %s",
                          (body.username,)).fetchone()
        try:
            hasher.verify(user["password_hash"] if user else dummy_hash, body.password)
        except VerifyMismatchError:
            raise HTTPException(401, "Invalid credentials") from None
        if user is None:
            raise HTTPException(401, "Invalid credentials")
        db.execute("DELETE FROM sessions WHERE expires_at <= now() OR hash = %s",
                   (digest(lab_session) if lab_session and len(lab_session) == 43 else "",))
        db.execute("INSERT INTO sessions VALUES (%s,%s,now() + interval '8 hours')",
                   (digest(token), user["id"]))
    response.set_cookie(cookie_name, token, max_age=28800, httponly=True,
                        secure=os.environ["PUBLIC_ORIGIN"].startswith("https:"), samesite="lax")
    return {"ok": True}


@router.get("/me")
def me(lab_session: Annotated[str | None, Cookie()] = None):
    return current_user(lab_session)


@router.post("/logout", status_code=204)
def logout(response: Response, lab_session: Annotated[str | None, Cookie()] = None):
    if lab_session and len(lab_session) == 43:
        with connect("lab_auth") as db:
            db.execute("DELETE FROM sessions WHERE hash = %s", (digest(lab_session),))
    response.delete_cookie(cookie_name, httponly=True,
                           secure=os.environ["PUBLIC_ORIGIN"].startswith("https:"), samesite="lax")
