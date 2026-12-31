from fastapi.testclient import TestClient
from priceTellerBot.main import app
from priceTellerBot.db import get_db
from priceTellerBot.models import MaterialCategory
from priceTellerBot.dependencies.auth import require_admin

def override_session(session):
    def provide():
        yield session
    return provide

def allow_admin():
    return None

def test_category_crud_pagination_filter_and_activation(session):
    app.dependency_overrides[get_db] = override_session(session)
    app.dependency_overrides[require_admin] = allow_admin
    try:
        client = TestClient(app)
        created = client.post("/api/v1/categories", json={"code":"cement","name_en":"Cement","name_am":"ሲሚንቶ"})
        assert created.status_code == 201
        item_id = created.json()["id"]
        assert client.get("/api/v1/categories?page=1&page_size=1&active=true").json()["total"] == 1
        assert client.get(f"/api/v1/categories/{item_id}").json()["name_am"] == "ሲሚንቶ"
        updated = client.put(f"/api/v1/categories/{item_id}", json={"code":"cement","name_en":"Cementitious","name_am":"ሲሚንቶ","description":"Binders"})
        assert updated.status_code == 200 and updated.json()["name_en"] == "Cementitious"
        assert client.patch(f"/api/v1/categories/{item_id}/activation?is_active=false").json()["is_active"] is False
        assert client.get("/api/v1/categories?active=false").json()["total"] == 1
        assert client.get("/api/v1/categories/987654").status_code == 404
    finally:
        app.dependency_overrides.clear()

def test_duplicate_category_code_is_conflict(session):
    app.dependency_overrides[get_db] = override_session(session)
    app.dependency_overrides[require_admin] = allow_admin
    try:
        client = TestClient(app)
        data = {"code":"steel","name_en":"Steel","name_am":"ብረት"}
        assert client.post("/api/v1/categories", json=data).status_code == 201
        response = client.post("/api/v1/categories", json=data)
        assert response.status_code == 409
    finally:
        app.dependency_overrides.clear()

def test_material_requires_supported_unit_and_bilingual_names(session):
    app.dependency_overrides[get_db] = override_session(session)
    app.dependency_overrides[require_admin] = allow_admin
    try:
        client = TestClient(app)
        category = client.post("/api/v1/categories", json={"code":"aggregate","name_en":"Aggregate","name_am":"ጠጠር"}).json()
        bad = client.post("/api/v1/materials", json={"code":"sand","category_id":category["id"],"name_en":"Sand","name_am":"አሸዋ","unit":"truck"})
        assert bad.status_code == 422
        good = client.post("/api/v1/materials", json={"code":"sand","category_id":category["id"],"name_en":"Sand","name_am":"አሸዋ","unit":"m3"})
        assert good.status_code == 201 and good.json()["unit"] == "m3"
    finally:
        app.dependency_overrides.clear()
