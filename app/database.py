from pymongo import ASCENDING, DESCENDING
from pymongo.asynchronous.database import AsyncDatabase


async def create_indexes(db: AsyncDatabase) -> None:
    """Indexes every query relies on. Creating an existing index is a no-op."""
    await db.users.create_index("email", unique=True)
    # Every transaction query filters by user and sorts/filters by date.
    await db.transactions.create_index([("user_id", ASCENDING), ("date", DESCENDING), ("created_at", DESCENDING)])
