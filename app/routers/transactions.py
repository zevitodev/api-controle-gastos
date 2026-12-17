from datetime import UTC, datetime
from typing import Annotated, Any

from bson import ObjectId
from fastapi import APIRouter, HTTPException, Query, Response, status
from pymongo import ReturnDocument

from app.dates import month_range, to_datetime
from app.dependencies import CurrentUser, Db
from app.money import from_cents, to_cents
from app.schemas import Month, TransactionCreate, TransactionOut, TransactionPage, TransactionType, TransactionUpdate

router = APIRouter(prefix="/transactions", tags=["transactions"])


def _out(doc: dict[str, Any]) -> TransactionOut:
    return TransactionOut(
        id=str(doc["_id"]),
        type=doc["type"],
        amount=from_cents(doc["amount_cents"]),
        category=doc["category"],
        description=doc["description"],
        date=doc["date"].date(),
        created_at=doc["created_at"],
    )


def _own(transaction_id: str, user: dict[str, Any]) -> dict[str, Any]:
    """Filter for one transaction of the logged user. Invalid id or someone else's -> 404 (never 403,
    so the API does not reveal that the id exists)."""
    if not ObjectId.is_valid(transaction_id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Transaction not found")
    return {"_id": ObjectId(transaction_id), "user_id": user["_id"]}


@router.post("", response_model=TransactionOut, status_code=status.HTTP_201_CREATED)
async def create_transaction(data: TransactionCreate, user: CurrentUser, db: Db) -> TransactionOut:
    doc = {
        "user_id": user["_id"],
        "type": data.type.value,
        "amount_cents": to_cents(data.amount),
        "category": data.category,
        "description": data.description.strip(),
        "date": to_datetime(data.date),
        "created_at": datetime.now(UTC),
    }
    result = await db.transactions.insert_one(doc)
    doc["_id"] = result.inserted_id
    return _out(doc)


@router.get("", response_model=TransactionPage)
async def list_transactions(
    user: CurrentUser,
    db: Db,
    month: Month | None = None,
    type: TransactionType | None = None,  # noqa: A002 - matches the public field name
    category: str | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> TransactionPage:
    query: dict[str, Any] = {"user_id": user["_id"]}
    if month:
        start, end = month_range(month)
        query["date"] = {"$gte": start, "$lt": end}
    if type:
        query["type"] = type.value
    if category:
        query["category"] = " ".join(category.split()).lower()

    cursor = db.transactions.find(query).sort([("date", -1), ("created_at", -1)]).skip(offset).limit(limit)
    items = [_out(doc) async for doc in cursor]
    total = await db.transactions.count_documents(query)
    return TransactionPage(items=items, total=total, limit=limit, offset=offset)


@router.get("/{transaction_id}", response_model=TransactionOut)
async def get_transaction(transaction_id: str, user: CurrentUser, db: Db) -> TransactionOut:
    doc = await db.transactions.find_one(_own(transaction_id, user))
    if doc is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Transaction not found")
    return _out(doc)


@router.patch("/{transaction_id}", response_model=TransactionOut)
async def update_transaction(transaction_id: str, data: TransactionUpdate, user: CurrentUser, db: Db) -> TransactionOut:
    changes = data.model_dump(exclude_unset=True, exclude_none=True)
    if "amount" in changes:
        changes["amount_cents"] = to_cents(changes.pop("amount"))
    if "date" in changes:
        changes["date"] = to_datetime(changes["date"])
    if "type" in changes:
        changes["type"] = changes["type"].value
    if "description" in changes:
        changes["description"] = changes["description"].strip()

    filter_ = _own(transaction_id, user)
    if changes:
        doc = await db.transactions.find_one_and_update(
            filter_, {"$set": changes}, return_document=ReturnDocument.AFTER
        )
    else:
        doc = await db.transactions.find_one(filter_)
    if doc is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Transaction not found")
    return _out(doc)


@router.delete("/{transaction_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_transaction(transaction_id: str, user: CurrentUser, db: Db) -> Response:
    result = await db.transactions.delete_one(_own(transaction_id, user))
    if result.deleted_count == 0:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Transaction not found")
    return Response(status_code=status.HTTP_204_NO_CONTENT)
