from tests.conftest import create_user


async def test_register_returns_user_without_password(client):
    r = await client.post(
        "/auth/register", json={"name": "Ana", "email": "Ana@Example.com", "password": "secret-password"}
    )
    assert r.status_code == 201
    body = r.json()
    assert body["email"] == "ana@example.com"  # stored in lower case
    assert "password" not in body and "password_hash" not in body


async def test_register_duplicate_email_is_409(client):
    await create_user(client)
    r = await client.post(
        "/auth/register", json={"name": "Ana 2", "email": "ANA@example.com", "password": "other-password"}
    )
    assert r.status_code == 409


async def test_register_validates_input(client):
    r = await client.post("/auth/register", json={"name": "A", "email": "not-an-email", "password": "short"})
    assert r.status_code == 422
    fields = {e["loc"][-1] for e in r.json()["detail"]}
    assert fields == {"name", "email", "password"}


async def test_login_wrong_password_and_unknown_email_look_the_same(client):
    await create_user(client)
    wrong = await client.post("/auth/login", data={"username": "ana@example.com", "password": "wrong-password"})
    unknown = await client.post("/auth/login", data={"username": "nobody@example.com", "password": "wrong-password"})
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json()


async def test_me_requires_a_valid_token(client, auth):
    assert (await client.get("/users/me")).status_code == 401
    assert (await client.get("/users/me", headers={"Authorization": "Bearer invalid"})).status_code == 401
    r = await client.get("/users/me", headers=auth)
    assert r.status_code == 200
    assert r.json()["name"] == "Ana"


async def test_health(client):
    r = await client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok", "database": "ok"}
