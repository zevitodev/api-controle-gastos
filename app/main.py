from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from pymongo import AsyncMongoClient

from app.config import get_settings
from app.database import create_indexes
from app.routers import auth, reports, transactions

DESCRIPTION = """
Personal finance API: register income and expenses and get monthly and yearly reports.

**How to try it here:** use `POST /auth/register` to create a user, then click **Authorize**
(top right) and log in with your e-mail and password.
"""


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    client = AsyncMongoClient(settings.mongo_url)
    app.state.db = client[settings.mongo_db]
    await create_indexes(app.state.db)
    yield
    await client.close()


app = FastAPI(title="Expense Tracker API", version="1.0.0", description=DESCRIPTION, lifespan=lifespan)
app.include_router(auth.router)
app.include_router(transactions.router)
app.include_router(reports.router)


@app.get("/health", tags=["health"])
async def health(request: Request) -> JSONResponse:
    """Used by Docker and monitors: 200 if MongoDB answers, 503 if not."""
    try:
        await request.app.state.db.command("ping")
    except Exception:
        return JSONResponse({"status": "error", "database": "unreachable"}, status_code=503)
    return JSONResponse({"status": "ok", "database": "ok"})
