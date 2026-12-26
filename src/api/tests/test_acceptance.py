import io
import os
import uuid
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager

import httpx
import psycopg
import pytest
from PIL import Image

from store import connect, digest

ORIGIN = os.getenv("LAB_TEST_ORIGIN", "http://localhost:3300")


def client():
    return httpx.Client(base_url="http://web:3000", headers={"Origin": ORIGIN})


@contextmanager
def login(username):
    with client() as browser:
        response = browser.post("/api/auth/login", json={"username": username, "password": os.environ["LAB_PASSWORD"]})
        assert response.status_code == 200, response.text
        yield browser


def image_bytes():
    buffer = io.BytesIO()
    Image.new("RGB", (3, 3), "navy").save(buffer, format="PNG")
    return buffer.getvalue()


def test_tenant_acceptance():
    with login("a-editor") as editor, login("a-viewer") as viewer, login("a-admin") as admin, login("b-admin") as other:
        image = image_bytes()
        created = editor.post("/api/assets", data={"title": "Tenant A sample"},
                              files={"file": ("sample.png", image, "image/png")})
        assert created.status_code == 201, created.text
        asset_id = created.json()["id"]
        path = f"/api/assets/{asset_id}"
        assert asset_id in {item["id"] for item in viewer.get("/api/assets").json()}
        assert viewer.get(path).json()["title"] == "Tenant A sample"
        assert viewer.get(path + "/file").content == image
        assert viewer.patch(path, json={"title": "Denied"}).status_code == 403
        assert viewer.delete(path).status_code == 403
        assert viewer.get(path).json()["title"] == "Tenant A sample"
        assert viewer.get(path + "/file").content == image
        assert asset_id not in {item["id"] for item in other.get("/api/assets").json()}
        for suffix in ("", "/file"):
            assert other.get(path + suffix).status_code == 404
        assert other.patch(path, json={"title": "Denied"}).status_code == 404
        assert other.delete(path).status_code == 404
        assert any(event["target"] == asset_id and event["outcome"] == "denied"
                   for event in admin.get("/api/audit-events").json())
        assert not any(event["target"] == asset_id and event["outcome"] == "allowed"
                       for event in other.get("/api/audit-events").json())
        viewer_id = viewer.get("/api/auth/me").json()["id"]
        assert all(item["id"] != viewer_id for item in other.get("/api/users").json())
        role_path = f"/api/users/{viewer_id}/role"
        assert other.patch(role_path, json={"role": "Admin"}).status_code == 404
        try:
            assert admin.patch(role_path, json={"role": "Editor"}).status_code == 200
            assert viewer.patch(path, json={"title": "Allowed"}).status_code == 200
            assert viewer.get(path).json()["title"] == "Allowed"
        finally:
            assert admin.patch(role_path, json={"role": "Viewer"}).status_code == 200
        assert editor.post("/api/assets", data={"title": "Invalid"},
                           files={"file": ("sample.png", b"invalid", "image/png")}).status_code == 422
        assert editor.post("/api/assets", data={"title": "Oversize"},
                           files={"file": ("oversize.png", b"x" * (5 * 1024 * 1024 + 1), "image/png")}).status_code == 413
        token = viewer.cookies["lab_session"]
        with connect("lab_auth") as db:
            db.execute("DELETE FROM sessions WHERE hash = %s", (digest(token),))
        assert viewer.get(path).status_code == 401
        assert editor.delete(path).status_code == 204
        assert admin.get(path + "/file").status_code == 404


def test_origin_expiry_and_logout():
    with login("a-viewer") as browser:
        assert browser.post("/api/auth/logout", headers={"Origin": "http://example.test"}).status_code == 403
        token = browser.cookies["lab_session"]
        assert browser.post("/api/auth/logout").status_code == 204
        browser.cookies.set("lab_session", token)
        assert browser.get("/api/auth/me").status_code == 401
    with login("a-viewer") as browser, connect("postgres") as db:
        db.execute("UPDATE sessions SET expires_at = now() WHERE hash = %s",
                   (digest(browser.cookies["lab_session"]),))
        db.commit()
        assert browser.get("/api/auth/me").status_code == 401


def test_rls_on_reused_connection():
    with connect("lab_app") as db:
        ident = uuid.uuid4()
        with db.transaction():
            db.execute("SELECT set_config('lab.tenant', 'A', true)")
            db.execute("INSERT INTO assets VALUES (%s,'A','RLS sample',%s,'ready',now())",
                       (ident, f"test/{ident}"))
        try:
            with db.transaction():
                db.execute("SELECT set_config('lab.tenant', 'B', true)")
                assert db.execute("SELECT id FROM assets WHERE id = %s", (ident,)).fetchone() is None
                assert db.execute("UPDATE assets SET title = 'Unexpected' WHERE id = %s", (ident,)).rowcount == 0
                with pytest.raises(psycopg.errors.InsufficientPrivilege), db.transaction():
                    db.execute("INSERT INTO assets VALUES (%s,'A','Unexpected',%s,'ready',now())",
                               (uuid.uuid4(), f"other/{ident}"))
            with db.transaction():
                assert db.execute("SELECT id FROM assets WHERE id = %s", (ident,)).fetchone() is None
        finally:
            with db.transaction():
                db.execute("SELECT set_config('lab.tenant', 'A', true)")
                db.execute("DELETE FROM assets WHERE id = %s", (ident,))


def test_invite_consumption_and_login_limit():
    invite = uuid.uuid4().hex
    username = f"check-{uuid.uuid4().hex}"
    with connect("postgres") as db:
        db.execute("INSERT INTO invites VALUES (%s,'A')", (digest(invite),))
    try:
        with client() as browser:
            payload = {"username": username, "password": os.environ["LAB_PASSWORD"], "invite": invite}
            first = browser.post("/api/auth/register", json=payload)
            second = browser.post("/api/auth/register", json={**payload, "username": "retry-" + username[6:]})
            assert first.status_code == second.status_code == 202
            assert first.json() == second.json()
        with login(username) as browser:
            assert browser.get("/api/auth/me").json()["role"] == "Viewer"
        with client() as browser:
            wrong = {"username": username, "password": "wrong-password-for-lab"}
            for _ in range(7):
                assert browser.post("/api/auth/login", json=wrong).status_code == 401
            assert browser.post("/api/auth/login", json=wrong).status_code == 429
    finally:
        with connect("postgres") as db:
            db.execute("DELETE FROM users WHERE username = %s", (username,))


def test_concurrent_admin_demotions_leave_one_admin():
    with login("a-admin") as admin, login("a-editor") as editor:
        admin_id = admin.get("/api/auth/me").json()["id"]
        editor_id = editor.get("/api/auth/me").json()["id"]
        try:
            assert admin.patch(f"/api/users/{editor_id}/role", json={"role": "Admin"}).status_code == 200
            with ThreadPoolExecutor(max_workers=2) as pool:
                first = pool.submit(admin.patch, f"/api/users/{editor_id}/role", json={"role": "Editor"})
                second = pool.submit(editor.patch, f"/api/users/{admin_id}/role", json={"role": "Editor"})
                assert sorted([first.result().status_code, second.result().status_code]) == [200, 403]
            assert [admin.get("/api/auth/me").json()["role"],
                    editor.get("/api/auth/me").json()["role"]].count("Admin") == 1
        finally:
            with connect("postgres") as db:
                db.execute("UPDATE users SET role = 'Admin' WHERE id = %s", (admin_id,))
                db.execute("UPDATE users SET role = 'Editor' WHERE id = %s", (editor_id,))
