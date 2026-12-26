import io
import logging
import os
from contextlib import contextmanager
from typing import Annotated, Literal
from uuid import UUID, uuid4

from botocore.exceptions import BotoCoreError, ClientError
from fastapi import Depends, FastAPI, Form, HTTPException, Request, UploadFile
from fastapi.responses import JSONResponse, Response
from PIL import Image, UnidentifiedImageError
from pydantic import BaseModel, ConfigDict, StringConstraints

from auth import current_user, router
from store import BUCKET, connect, storage

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
app.include_router(router)
User = Annotated[dict, Depends(current_user)]
Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=150)]
IMAGE_LIMIT = 5 * 1024 * 1024
BODY_LIMIT = IMAGE_LIMIT + 128 * 1024
Image.MAX_IMAGE_PIXELS = 16_000_000
logger = logging.getLogger(__name__)


@app.middleware("http")
async def request_boundary(request: Request, call_next):
    if request.method not in {"GET", "HEAD", "OPTIONS"}:
        if request.headers.get("origin") != os.environ["PUBLIC_ORIGIN"]:
            return JSONResponse({"detail": "Origin denied"}, status_code=403)
        # Cap actual bytes, including multipart overhead, before handing data to parsers.
        body = bytearray()
        async for chunk in request.stream():
            if len(body) + len(chunk) > BODY_LIMIT:
                return JSONResponse({"detail": "Request too large"}, status_code=413)
            body.extend(chunk)
        request._body = bytes(body)
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


@contextmanager
def tenant_db(user):
    with connect("lab_app") as db:
        db.execute("SELECT set_config('lab.tenant', %s, true)", (user["tenant_id"],))
        yield db


def audit(db, user, operation, target, outcome="allowed"):
    db.execute(
        """INSERT INTO audit_events (tenant_id, actor, target, operation, outcome)
           VALUES (%s,%s,%s,%s,%s)""",
        (user["tenant_id"], user["id"], target, operation, outcome),
    )


@contextmanager
def operation(user, name, target=None):
    try:
        with tenant_db(user) as db:
            yield db
            audit(db, user, name, target)
    except HTTPException:
        with tenant_db(user) as db:
            audit(db, user, name, target, "denied")
        raise


def require_role(user, *roles):
    if user["role"] not in roles:
        raise HTTPException(403, "Operation denied")


def asset(db, asset_id, lock=False):
    query = "SELECT id, title, object_key FROM assets WHERE id = %s AND state = 'ready'"
    row = db.execute(query + (" FOR UPDATE" if lock else ""), (asset_id,)).fetchone()
    if row is None:
        raise HTTPException(404, "Asset not found")
    return row


def public_asset(row):
    return {"id": row["id"], "title": row["title"]}


def image_content(upload):
    data = upload.file.read(IMAGE_LIMIT + 1)
    if len(data) > IMAGE_LIMIT:
        raise HTTPException(413, "Image too large")
    try:
        with Image.open(io.BytesIO(data), formats=["PNG", "JPEG"]) as image:
            if image.width * image.height > Image.MAX_IMAGE_PIXELS or getattr(image, "is_animated", False):
                raise HTTPException(422, "Unsupported image dimensions or frames")
            media_type = Image.MIME[image.format]
            image.verify()
        with Image.open(io.BytesIO(data), formats=["PNG", "JPEG"]) as image:
            image.load()
    except (UnidentifiedImageError, OSError, ValueError, SyntaxError, Image.DecompressionBombError):
        raise HTTPException(422, "Invalid PNG or JPEG") from None
    return data, media_type


def remove_objects(user):
    # Persist intent in PostgreSQL so interrupted cleanup can be retried.
    with tenant_db(user) as db:
        rows = db.execute(
            """SELECT id, object_key FROM assets
               WHERE state = 'deleted' OR (state = 'pending' AND updated_at < now() - interval '10 minutes')
               LIMIT 25 FOR UPDATE SKIP LOCKED"""
        ).fetchall()
        for row in rows:
            try:
                storage().delete_object(Bucket=BUCKET, Key=row["object_key"])
            except (BotoCoreError, ClientError):
                logger.warning("Object cleanup deferred for asset %s", row["id"])
            else:
                db.execute("DELETE FROM assets WHERE id = %s", (row["id"],))


@app.get("/api/health")
def health():
    with connect("lab_app") as db:
        db.execute("SELECT 1")
    storage().head_bucket(Bucket=BUCKET)
    release = os.getenv("RELEASE_SHA")
    return {"ok": True, "release": release} if release else {"ok": True}


@app.get("/api/assets")
def list_assets(user: User):
    with operation(user, "asset.list") as db:
        return db.execute("SELECT id, title FROM assets WHERE state = 'ready' ORDER BY title, id").fetchall()


@app.get("/api/assets/{asset_id}")
def get_asset(asset_id: UUID, user: User):
    with operation(user, "asset.read", asset_id) as db:
        return public_asset(asset(db, asset_id))


@app.get("/api/assets/{asset_id}/file")
def get_file(asset_id: UUID, user: User):
    with operation(user, "asset.download", asset_id) as db:
        row = asset(db, asset_id, lock=True)
        try:
            result = storage().get_object(Bucket=BUCKET, Key=row["object_key"])
            with result["Body"] as body:
                return Response(body.read(), media_type=result["ContentType"],
                                headers={"Content-Disposition": "inline"})
        except (BotoCoreError, ClientError):
            raise HTTPException(503, "Storage unavailable") from None


@app.post("/api/assets", status_code=201)
def create_asset(user: User, title: Annotated[Title, Form()], file: UploadFile):
    asset_id = uuid4()
    try:
        require_role(user, "Editor", "Admin")
        data, media_type = image_content(file)
    except HTTPException:
        with tenant_db(user) as db:
            audit(db, user, "asset.create", None, "denied")
        raise
    remove_objects(user)
    key = f'{user["tenant_id"]}/{asset_id}'
    with tenant_db(user) as db:
        db.execute("INSERT INTO assets (id, tenant_id, title, object_key, state) VALUES (%s,%s,%s,%s,'pending')",
                   (asset_id, user["tenant_id"], title, key))
    try:
        with operation(user, "asset.create", asset_id) as db:
            pending = db.execute("SELECT id FROM assets WHERE id = %s AND state = 'pending' FOR UPDATE",
                                 (asset_id,)).fetchone()
            if pending is None:
                raise HTTPException(503, "Upload reservation expired")
            try:
                storage().put_object(Bucket=BUCKET, Key=key, Body=data, ContentType=media_type)
            except (BotoCoreError, ClientError):
                raise HTTPException(503, "Storage unavailable") from None
            db.execute("UPDATE assets SET state = 'ready', updated_at = now() WHERE id = %s", (asset_id,))
    except Exception:
        with tenant_db(user) as db:
            db.execute("UPDATE assets SET state = 'deleted' WHERE id = %s AND state = 'pending'", (asset_id,))
        remove_objects(user)
        raise
    return {"id": asset_id, "title": title}


class AssetUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: Title


@app.patch("/api/assets/{asset_id}")
def update_asset(asset_id: UUID, body: AssetUpdate, user: User):
    with operation(user, "asset.update", asset_id) as db:
        asset(db, asset_id, lock=True)
        require_role(user, "Editor", "Admin")
        db.execute("UPDATE assets SET title = %s WHERE id = %s", (body.title, asset_id))
    return {"id": asset_id, "title": body.title}


@app.delete("/api/assets/{asset_id}", status_code=204)
def delete_asset(asset_id: UUID, user: User):
    with operation(user, "asset.delete", asset_id) as db:
        asset(db, asset_id, lock=True)
        require_role(user, "Editor", "Admin")
        db.execute("UPDATE assets SET state = 'deleted' WHERE id = %s", (asset_id,))
    remove_objects(user)


class RoleUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    role: Literal["Viewer", "Editor", "Admin"]


@app.get("/api/users")
def list_users(user: User):
    with operation(user, "user.list") as db:
        require_role(user, "Admin")
        return db.execute("SELECT id, username, role FROM users ORDER BY username").fetchall()


@app.patch("/api/users/{user_id}/role")
def change_role(user_id: UUID, body: RoleUpdate, user: User):
    with operation(user, "user.role", user_id) as db:
        db.execute("SELECT pg_advisory_xact_lock(hashtext(%s))", ("lab.roles:" + user["tenant_id"],))
        actor = db.execute("SELECT role FROM users WHERE id = %s", (user["id"],)).fetchone()
        if actor is None or actor["role"] != "Admin":
            raise HTTPException(403, "Operation denied")
        if user_id == user["id"]:
            raise HTTPException(403, "Cannot change your own role")
        row = db.execute("UPDATE users SET role = %s WHERE id = %s RETURNING id, username, role",
                         (body.role, user_id)).fetchone()
        if row is None:
            raise HTTPException(404, "User not found")
        return row


@app.get("/api/audit-events")
def list_audit_events(user: User):
    with tenant_db(user) as db:
        require_role(user, "Admin")
        return db.execute(
            """SELECT id, actor, target, operation, outcome, occurred_at
               FROM audit_events ORDER BY id DESC LIMIT 100"""
        ).fetchall()
