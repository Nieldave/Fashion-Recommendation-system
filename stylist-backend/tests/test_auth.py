def test_register_returns_tokens(client, unique_email):
    resp = client.post("/api/v1/auth/register", json={"email": unique_email, "password": "testpassword123"})
    assert resp.status_code == 201
    body = resp.json()
    assert "access_token" in body
    assert "refresh_token" in body
    assert body["token_type"] == "bearer"


def test_register_duplicate_email_rejected(client, unique_email):
    payload = {"email": unique_email, "password": "testpassword123"}
    first = client.post("/api/v1/auth/register", json=payload)
    assert first.status_code == 201

    second = client.post("/api/v1/auth/register", json=payload)
    assert second.status_code == 400
    assert "already registered" in second.json()["detail"].lower()


def test_login_success(client, unique_email):
    client.post("/api/v1/auth/register", json={"email": unique_email, "password": "testpassword123"})
    resp = client.post("/api/v1/auth/login", json={"email": unique_email, "password": "testpassword123"})
    assert resp.status_code == 200
    assert "access_token" in resp.json()


def test_login_wrong_password_rejected(client, unique_email):
    client.post("/api/v1/auth/register", json={"email": unique_email, "password": "testpassword123"})
    resp = client.post("/api/v1/auth/login", json={"email": unique_email, "password": "wrong-password"})
    assert resp.status_code == 401


def test_login_nonexistent_user_rejected(client, unique_email):
    resp = client.post("/api/v1/auth/login", json={"email": unique_email, "password": "whatever123"})
    assert resp.status_code == 401


def test_me_requires_auth(client):
    resp = client.get("/api/v1/auth/me")
    assert resp.status_code == 401


def test_me_returns_current_user(registered_user):
    client, headers, email = registered_user
    resp = client.get("/api/v1/auth/me", headers=headers)
    assert resp.status_code == 200
    body = resp.json()
    assert body["email"] == email
    assert body["is_admin"] is False


def test_refresh_token_issues_new_pair(client, unique_email):
    register = client.post("/api/v1/auth/register", json={"email": unique_email, "password": "testpassword123"})
    refresh_token = register.json()["refresh_token"]

    resp = client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_token})
    assert resp.status_code == 200
    assert "access_token" in resp.json()


def test_refresh_rejects_access_token_used_as_refresh(client, unique_email):
    register = client.post("/api/v1/auth/register", json={"email": unique_email, "password": "testpassword123"})
    access_token = register.json()["access_token"]

    resp = client.post("/api/v1/auth/refresh", json={"refresh_token": access_token})
    assert resp.status_code == 401


def test_google_login_not_implemented(client):
    resp = client.post("/api/v1/auth/google", json={"id_token": "fake"})
    assert resp.status_code == 501


def test_invalid_bearer_token_rejected(client):
    resp = client.get("/api/v1/auth/me", headers={"Authorization": "Bearer garbage-token"})
    assert resp.status_code == 401
