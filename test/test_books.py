from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

BOOKS_URL = "/api/books"
AUTHORS_URL = "/api/authors"
LOGIN_URL = "/api/auth/login"   

def login_get_token(email, password):
    r = client.post(LOGIN_URL, json={"email": email, "password": password})
    assert r.status_code == 200, f"Login failed: {r.text}"
    return r.json()["access_token"]
    
def ensure_author_exists(admin_email="admin@gmail.com", admin_password="admin123"):
    token = login_get_token(admin_email, admin_password)
    r = client.get(AUTHORS_URL + "/")
    if r.status_code == 200 and r.json().get("results"):
        return r.json()["results"][0]["id"]

    resp = client.post(
        AUTHORS_URL + "/",
        headers={"Authorization": f"Bearer {token}"},
        json={"name": "Test Author"},
    )
    assert resp.status_code in (200, 201), resp.text
    return resp.json()["id"]


def test_books_list_public(db_session):
    response = client.get(BOOKS_URL + "/")
    assert response.status_code == 200
    data = response.json()
    assert "results" in data
    assert isinstance(data["results"], list)


def test_create_book_requires_admin(normal_user, db_session):
    token = login_get_token("normal@gmail.com", "normal123")
    author_id = ensure_author_exists()
    resp = client.post(
        BOOKS_URL + "/",
        headers={"Authorization": f"Bearer {token}"},
        json={"title": "User Created Book", "pages": 111, "author_id": author_id},
    )
    assert resp.status_code in (401, 403)


def test_create_book_with_admin(admin_user, db_session):
    token = login_get_token("admin@gmail.com", "admin123")
    author_id = ensure_author_exists()
    resp = client.post(
        BOOKS_URL + "/",
        headers={"Authorization": f"Bearer {token}"},
        json={"title": "Admin Created Book", "pages": 222, "author_id": author_id},
    )
    assert resp.status_code in (200, 201), resp.text
    data = resp.json()
    assert data["title"] == "Admin Created Book"
    assert data["author_id"] == author_id


def test_get_book_detail(admin_user, db_session):
    token = login_get_token("admin@gmail.com", "admin123")
    author_id = ensure_author_exists()
    create_resp = client.post(
        BOOKS_URL + "/",
        headers={"Authorization": f"Bearer {token}"},
        json={"title": "Detail Book", "pages": 333, "author_id": author_id},
    )
    assert create_resp.status_code in (200, 201), create_resp.text
    book_id = create_resp.json()["id"]

    r = client.get(f"{BOOKS_URL}/{book_id}")
    assert r.status_code == 200
    data = r.json()
    assert data["id"] == book_id
    assert data["title"] == "Detail Book"