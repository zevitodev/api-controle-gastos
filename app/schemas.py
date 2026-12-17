import datetime as dt
from decimal import Decimal
from enum import StrEnum
from typing import Annotated

from pydantic import BaseModel, EmailStr, Field, field_validator

Money = Annotated[Decimal, Field(gt=0, max_digits=12, decimal_places=2, examples=["49.90"])]
Month = Annotated[str, Field(pattern=r"^\d{4}-(0[1-9]|1[0-2])$", examples=["2026-12"])]


# ---------- Users ----------
class UserCreate(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class UserOut(BaseModel):
    id: str
    name: str
    email: EmailStr


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


# ---------- Transactions ----------
class TransactionType(StrEnum):
    income = "income"
    expense = "expense"


def _normalize_category(value: str) -> str:
    value = " ".join(value.split()).lower()
    if not value:
        raise ValueError("category cannot be empty")
    return value


class TransactionCreate(BaseModel):
    type: TransactionType
    amount: Money
    category: str = Field(min_length=1, max_length=40, examples=["food"])
    description: str = Field(default="", max_length=200)
    date: dt.date

    @field_validator("category")
    @classmethod
    def _category(cls, value: str) -> str:
        return _normalize_category(value)


class TransactionUpdate(BaseModel):
    """All fields optional: only the ones sent are changed (PATCH)."""

    type: TransactionType | None = None
    amount: Money | None = None
    category: str | None = Field(default=None, min_length=1, max_length=40)
    description: str | None = Field(default=None, max_length=200)
    date: dt.date | None = None

    @field_validator("category")
    @classmethod
    def _category(cls, value: str | None) -> str | None:
        return None if value is None else _normalize_category(value)


class TransactionOut(BaseModel):
    id: str
    type: TransactionType
    amount: Decimal
    category: str
    description: str
    date: dt.date
    created_at: dt.datetime


class TransactionPage(BaseModel):
    items: list[TransactionOut]
    total: int
    limit: int
    offset: int


# ---------- Reports ----------
class CategoryTotal(BaseModel):
    category: str
    total: Decimal
    count: int


class MonthlySummary(BaseModel):
    month: str
    income: Decimal
    expense: Decimal
    balance: Decimal
    expenses_by_category: list[CategoryTotal]


class MonthTotals(BaseModel):
    month: str
    income: Decimal
    expense: Decimal
    balance: Decimal


class YearlyReport(BaseModel):
    year: int
    income: Decimal
    expense: Decimal
    balance: Decimal
    months: list[MonthTotals]
