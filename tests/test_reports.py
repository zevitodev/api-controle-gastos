from tests.test_transactions import tx


async def test_monthly_summary(client, auth):
    entries = [
        tx(type="income", amount="3000.00", category="salary"),
        tx(amount="1200.00", category="rent"),
        tx(amount="80.10", category="food"),
        tx(amount="19.90", category="food"),
        tx(amount="999.99", date="2026-11-30", category="rent"),  # other month: ignored
    ]
    for e in entries:
        await client.post("/transactions", json=e, headers=auth)

    r = await client.get("/reports/summary", params={"month": "2026-12"}, headers=auth)
    assert r.status_code == 200
    body = r.json()
    assert body["income"] == "3000.00"
    assert body["expense"] == "1300.00"  # 1200 + 80.10 + 19.90, exact
    assert body["balance"] == "1700.00"
    assert body["expenses_by_category"] == [
        {"category": "rent", "total": "1200.00", "count": 1},
        {"category": "food", "total": "100.00", "count": 2},
    ]


async def test_summary_of_empty_month_is_zero(client, auth):
    body = (await client.get("/reports/summary", params={"month": "2026-01"}, headers=auth)).json()
    assert body["income"] == body["expense"] == body["balance"] == "0.00"
    assert body["expenses_by_category"] == []


async def test_yearly_report_has_twelve_months(client, auth):
    await client.post("/transactions", json=tx(type="income", amount="100", date="2026-03-10"), headers=auth)
    await client.post("/transactions", json=tx(amount="40", date="2026-03-20"), headers=auth)
    await client.post("/transactions", json=tx(amount="10", date="2026-12-31"), headers=auth)
    await client.post("/transactions", json=tx(amount="500", date="2027-01-01"), headers=auth)  # other year

    body = (await client.get("/reports/yearly", params={"year": 2026}, headers=auth)).json()
    assert len(body["months"]) == 12
    assert body["months"][2] == {"month": "2026-03", "income": "100.00", "expense": "40.00", "balance": "60.00"}
    assert body["months"][0]["balance"] == "0.00"
    assert (body["income"], body["expense"], body["balance"]) == ("100.00", "50.00", "50.00")
