from tests.conftest import create_user


def tx(**changes) -> dict:
    data = {"type": "expense", "amount": "12.50", "category": "Food", "description": "Lunch", "date": "2026-12-05"}
    return data | changes


async def test_create_keeps_exact_cents_and_normalizes_category(client, auth):
    r = await client.post("/transactions", json=tx(amount="0.10", category="  Health   Care "), headers=auth)
    assert r.status_code == 201
    body = r.json()
    assert body["amount"] == "0.10"
    assert body["category"] == "health care"
    assert body["date"] == "2026-12-05"


async def test_create_validates_amount(client, auth):
    for amount in ["0", "-5", "1.234", "abc"]:
        r = await client.post("/transactions", json=tx(amount=amount), headers=auth)
        assert r.status_code == 422, amount


async def test_requires_login(client):
    assert (await client.get("/transactions")).status_code == 401
    assert (await client.post("/transactions", json=tx())).status_code == 401


async def test_list_filters_and_pagination(client, auth):
    for i in range(5):
        await client.post("/transactions", json=tx(date=f"2026-12-0{i + 1}"), headers=auth)
    await client.post("/transactions", json=tx(type="income", amount="3000", category="salary"), headers=auth)
    await client.post("/transactions", json=tx(date="2026-11-30"), headers=auth)

    r = await client.get("/transactions", params={"month": "2026-12", "type": "expense", "limit": 2}, headers=auth)
    page = r.json()
    assert page["total"] == 5
    assert [t["date"] for t in page["items"]] == ["2026-12-05", "2026-12-04"]  # newest first

    r = await client.get(
        "/transactions", params={"month": "2026-12", "type": "expense", "limit": 2, "offset": 4}, headers=auth
    )
    assert [t["date"] for t in r.json()["items"]] == ["2026-12-01"]

    r = await client.get("/transactions", params={"category": "SALARY"}, headers=auth)
    assert r.json()["total"] == 1

    r = await client.get("/transactions", params={"month": "2026-13"}, headers=auth)
    assert r.status_code == 422


async def test_users_cannot_see_or_change_each_other(client, auth):
    created = (await client.post("/transactions", json=tx(), headers=auth)).json()
    other = await create_user(client, email="bob@example.com")

    url = f"/transactions/{created['id']}"
    assert (await client.get(url, headers=other)).status_code == 404
    assert (await client.patch(url, json={"amount": "1.00"}, headers=other)).status_code == 404
    assert (await client.delete(url, headers=other)).status_code == 404
    assert (await client.get("/transactions", headers=other)).json()["total"] == 0
    # Still intact for the owner
    assert (await client.get(url, headers=auth)).json()["amount"] == "12.50"


async def test_update_and_delete(client, auth):
    created = (await client.post("/transactions", json=tx(), headers=auth)).json()
    url = f"/transactions/{created['id']}"

    r = await client.patch(url, json={"amount": "20", "category": "Transport"}, headers=auth)
    assert r.status_code == 200
    assert r.json()["amount"] == "20.00"
    assert r.json()["category"] == "transport"
    assert r.json()["description"] == "Lunch"  # untouched

    assert (await client.delete(url, headers=auth)).status_code == 204
    assert (await client.get(url, headers=auth)).status_code == 404
    assert (await client.delete(url, headers=auth)).status_code == 404


async def test_invalid_id_is_404(client, auth):
    assert (await client.get("/transactions/not-an-id", headers=auth)).status_code == 404
