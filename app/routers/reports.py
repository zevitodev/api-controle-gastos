import datetime as dt
from typing import Annotated

from fastapi import APIRouter, Query

from app.dates import month_range
from app.dependencies import CurrentUser, Db
from app.money import from_cents
from app.schemas import CategoryTotal, Month, MonthlySummary, MonthTotals, YearlyReport

router = APIRouter(prefix="/reports", tags=["reports"])


@router.get("/summary", response_model=MonthlySummary)
async def monthly_summary(month: Month, user: CurrentUser, db: Db) -> MonthlySummary:
    """Income, expenses and balance of one month, plus expenses grouped by category.
    All the math runs inside MongoDB in a single aggregation ($facet)."""
    start, end = month_range(month)
    pipeline = [
        {"$match": {"user_id": user["_id"], "date": {"$gte": start, "$lt": end}}},
        {
            "$facet": {
                "totals": [{"$group": {"_id": "$type", "cents": {"$sum": "$amount_cents"}}}],
                "by_category": [
                    {"$match": {"type": "expense"}},
                    {"$group": {"_id": "$category", "cents": {"$sum": "$amount_cents"}, "count": {"$sum": 1}}},
                    {"$sort": {"cents": -1, "_id": 1}},
                ],
            }
        },
    ]
    result = await (await db.transactions.aggregate(pipeline)).to_list()
    facet = result[0]
    totals = {row["_id"]: row["cents"] for row in facet["totals"]}
    income, expense = totals.get("income", 0), totals.get("expense", 0)
    return MonthlySummary(
        month=month,
        income=from_cents(income),
        expense=from_cents(expense),
        balance=from_cents(income - expense),
        expenses_by_category=[
            CategoryTotal(category=row["_id"], total=from_cents(row["cents"]), count=row["count"])
            for row in facet["by_category"]
        ],
    )


@router.get("/yearly", response_model=YearlyReport)
async def yearly_report(year: Annotated[int, Query(ge=2000, le=2100)], user: CurrentUser, db: Db) -> YearlyReport:
    """Totals for each of the 12 months of a year (months without transactions come as zero)."""
    pipeline = [
        {
            "$match": {
                "user_id": user["_id"],
                "date": {"$gte": dt.datetime(year, 1, 1), "$lt": dt.datetime(year + 1, 1, 1)},
            }
        },
        {"$group": {"_id": {"month": {"$month": "$date"}, "type": "$type"}, "cents": {"$sum": "$amount_cents"}}},
    ]
    rows = await (await db.transactions.aggregate(pipeline)).to_list()
    cents = {(row["_id"]["month"], row["_id"]["type"]): row["cents"] for row in rows}

    months = []
    for m in range(1, 13):
        inc, exp = cents.get((m, "income"), 0), cents.get((m, "expense"), 0)
        months.append(
            MonthTotals(
                month=f"{year}-{m:02d}", income=from_cents(inc), expense=from_cents(exp), balance=from_cents(inc - exp)
            )
        )
    total_inc = sum(v for (_, t), v in cents.items() if t == "income")
    total_exp = sum(v for (_, t), v in cents.items() if t == "expense")
    return YearlyReport(
        year=year,
        income=from_cents(total_inc),
        expense=from_cents(total_exp),
        balance=from_cents(total_inc - total_exp),
        months=months,
    )
