import os
import httpx
try:
    import dlt
except ImportError:
    dlt = None
from datetime import date, datetime
from decimal import Decimal
from sqlalchemy.orm import Session
from sqlalchemy.dialects.postgresql import insert as pg_insert

from models.customer import Customer

FLASK_BASE_URL = os.getenv("FLASK_BASE_URL", "http://mock-server:5000")
FETCH_LIMIT = 100 

# Fetch ALL customers from Flask (handles pagination)
def fetch_all_customers_from_flask() -> list[dict]:
    """
    Pages through Flask /api/customers until all records are fetched.
    Returns a flat list of customer dicts.
    """
    all_customers = []
    page = 1

    with httpx.Client(timeout=30) as client:
        while True:
            response = client.get(
                f"{FLASK_BASE_URL}/api/customers",
                params={"page": page, "limit": FETCH_LIMIT},
            )
            response.raise_for_status()
            payload = response.json()

            batch = payload.get("data", [])
            all_customers.extend(batch)

            total = payload.get("total", 0)
            if not batch or len(batch) < FETCH_LIMIT:
                break

            page += 1

    return all_customers


# Type-coerce raw dict → DB-safe dict
def _coerce(record: dict) -> dict:
    """Convert JSON strings to Python types expected by SQLAlchemy."""

    dob = record.get("date_of_birth")
    if isinstance(dob, str) and dob:
        dob = date.fromisoformat(dob)

    created = record.get("created_at")
    if isinstance(created, str) and created:
        created = datetime.fromisoformat(created)

    balance = record.get("account_balance")
    if balance is not None:
        balance = Decimal(str(balance))

    return {
        "customer_id":     record["customer_id"],
        "first_name":      record["first_name"],
        "last_name":       record["last_name"],
        "email":           record["email"],
        "phone":           record.get("phone"),
        "address":         record.get("address"),
        "date_of_birth":   dob,
        "account_balance": balance,
        "created_at":      created,
    }


# Upsert into PostgreSQL via SQLAlchemy
def upsert_customers(db: Session, records: list[dict]) -> int:
    """
    Upserts a list of customer dicts into the customers table.
    Uses PostgreSQL INSERT … ON CONFLICT DO UPDATE (true upsert).
    Returns the number of records processed.
    """
    if not records:
        return 0

    coerced = [_coerce(r) for r in records]

    stmt = pg_insert(Customer).values(coerced)
    stmt = stmt.on_conflict_do_update(
        index_elements=["customer_id"],
        set_={
            "first_name":      stmt.excluded.first_name,
            "last_name":       stmt.excluded.last_name,
            "email":           stmt.excluded.email,
            "phone":           stmt.excluded.phone,
            "address":         stmt.excluded.address,
            "date_of_birth":   stmt.excluded.date_of_birth,
            "account_balance": stmt.excluded.account_balance,
            "created_at":      stmt.excluded.created_at,
        },
    )

    db.execute(stmt)
    db.commit()
    return len(coerced)
