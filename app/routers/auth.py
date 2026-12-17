from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from pymongo.errors import DuplicateKeyError

from app.dependencies import AppSettings, CurrentUser, Db
from app.schemas import Token, UserCreate, UserOut
from app.security import create_access_token, hash_password, verify_password

router = APIRouter()


def _user_out(user: dict) -> UserOut:
    return UserOut(id=str(user["_id"]), name=user["name"], email=user["email"])


@router.post("/auth/register", response_model=UserOut, status_code=status.HTTP_201_CREATED, tags=["auth"])
async def register(data: UserCreate, db: Db) -> UserOut:
    user = {
        "name": data.name.strip(),
        "email": data.email.lower(),
        "password_hash": hash_password(data.password),
        "created_at": datetime.now(UTC),
    }
    try:
        result = await db.users.insert_one(user)
    except DuplicateKeyError:
        # The unique index decides, so two simultaneous sign-ups cannot both win.
        raise HTTPException(status.HTTP_409_CONFLICT, "E-mail already registered") from None
    user["_id"] = result.inserted_id
    return _user_out(user)


@router.post("/auth/login", response_model=Token, tags=["auth"])
async def login(form: Annotated[OAuth2PasswordRequestForm, Depends()], db: Db, settings: AppSettings) -> Token:
    """OAuth2 password flow: send `username` (the e-mail) and `password` as form fields."""
    user = await db.users.find_one({"email": form.username.lower()})
    if not verify_password(form.password, user["password_hash"] if user else None):
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED, "Incorrect e-mail or password", headers={"WWW-Authenticate": "Bearer"}
        )
    return Token(access_token=create_access_token(str(user["_id"]), settings))


@router.get("/users/me", response_model=UserOut, tags=["users"])
async def me(user: CurrentUser) -> UserOut:
    return _user_out(user)
