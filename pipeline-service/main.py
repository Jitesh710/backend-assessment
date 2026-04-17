from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from database import get_db, init_db
from models.customer import Customer
from services.ingestion import fetch_all_customers_from_flask, upsert_customers


# Lifespan: create tables on startup
@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="Customer Data Pipeline",
    description="Ingests customer data from Flask mock server into PostgreSQL",
    version="1.0.0",
    lifespan=lifespan,
)


# GET /api/health
@app.get("/api/health")
def health_check(db: Session = Depends(get_db)):
    try:
        count = db.query(Customer).count()
        db_status = "connected"
    except Exception:
        count = 0
        db_status = "unavailable"

    return {
        "status": "healthy",
        "service": "pipeline-service",
        "database": db_status,
        "customers_in_db": count,
    }


# POST /api/ingest
@app.post("/api/ingest")
def ingest_customers(db: Session = Depends(get_db)):
    """
    1. Fetches all customers from Flask (auto-handles pagination)
    2. Upserts them into PostgreSQL
    3. Returns count of records processed
    """
    try:
        records = fetch_all_customers_from_flask()
    except Exception as e:
        raise HTTPException(
            status_code=502,
            detail=f"Failed to fetch data from mock server: {str(e)}"
        )

    if not records:
        raise HTTPException(status_code=404, detail="No customer data returned from mock server")

    try:
        count = upsert_customers(db, records)
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to upsert records into database: {str(e)}"
        )

    return {
        "status": "success",
        "records_processed": count,
    }


# GET /api/customers  (paginated)
@app.get("/api/customers")
def get_customers(
    page: int = Query(default=1, ge=1, description="Page number (1-based)"),
    limit: int = Query(default=10, ge=1, le=100, description="Records per page"),
    db: Session = Depends(get_db),
):
    total = db.query(Customer).count()
    offset = (page - 1) * limit
    customers = db.query(Customer).offset(offset).limit(limit).all()

    return {
        "data": [c.to_dict() for c in customers],
        "total": total,
        "page": page,
        "limit": limit,
        "total_pages": (total + limit - 1) // limit if total > 0 else 0,
    }


# GET /api/customers/{id}
@app.get("/api/customers/{customer_id}")
def get_customer(customer_id: str, db: Session = Depends(get_db)):
    customer = db.query(Customer).filter(Customer.customer_id == customer_id).first()
    if not customer:
        raise HTTPException(
            status_code=404,
            detail=f"Customer '{customer_id}' not found"
        )
    return {"data": customer.to_dict()}


# Entry point
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=False)
