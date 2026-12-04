"""Expired tokens and course-material permissions."""
from datetime import datetime, timedelta, timezone

import jwt

from app.routers import materials


def test_expired_token_is_401(client):
    past = datetime.now(timezone.utc) - timedelta(minutes=5)
    token = jwt.encode({"sub": "1", "role": "admin", "iat": past - timedelta(minutes=30), "exp": past},
                       "test-secret-test-secret-test-secret-1234", algorithm="HS256")
    r = client.get("/students", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 401


def test_materials_permissions(client, headers, tmp_path, monkeypatch):
    monkeypatch.setattr(materials, "UPLOAD_DIR", tmp_path)       # keep test files out of data/
    pdf = {"file": ("lecture1.pdf", b"%PDF-1.4 test", "application/pdf")}

    assert client.post("/materials", data={"title": "L1"}, files=pdf, headers=headers["student"]).status_code == 403
    assert client.post("/materials", data={"title": "L1"}, files=pdf, headers=headers["admin"]).status_code == 403
    bad = {"file": ("virus.exe", b"MZ", "application/octet-stream")}
    assert client.post("/materials", data={"title": "x"}, files=bad, headers=headers["instructor"]).status_code == 400

    r = client.post("/materials", data={"title": "L1"}, files=pdf, headers=headers["instructor"])
    assert r.status_code == 201
    material_id = r.json()["id"]

    assert any(m["id"] == material_id for m in client.get("/materials", headers=headers["student"]).json())
    d = client.get(f"/materials/{material_id}/download", headers=headers["student"])
    assert d.status_code == 200 and d.content == b"%PDF-1.4 test"
    assert client.get("/materials", headers=headers["admin"]).status_code == 403

def test_fake_pdf_is_rejected(client, headers, tmp_path, monkeypatch):
        monkeypatch.setattr(materials, "UPLOAD_DIR", tmp_path)
        fake = {"file": ("notes.pdf", b"MZ this is really a program", "application/pdf")}
        r = client.post("/materials", data={"title": "Fake"}, files=fake, headers=headers["instructor"])
        assert r.status_code == 400