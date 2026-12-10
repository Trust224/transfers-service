from decimal import Decimal
from typing import Annotated, Optional

from fastapi import FastAPI, HTTPException, Path
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from app.db import get_conn
from app.fee import calculate_fee

MIN_AMOUNT = Decimal("10")
MAX_AMOUNT = Decimal("1000")
VALID_STATUSES = {"PENDING", "PAID", "FAILED", "CANCELLED"}
BIGINT_MAX = 9223372036854775807

PathId = Annotated[int, Path(gt=0, le=BIGINT_MAX)]
BodyId = Annotated[int, Field(gt=0, le=BIGINT_MAX)]

app = FastAPI(title="Wiremit Transfers Service")


class TransferIn(BaseModel):
    customerId: BodyId
    recipientId: BodyId
    amount: Decimal = Field(decimal_places=2)


@app.exception_handler(RequestValidationError)
async def validation_handler(request, exc):
    """FastAPI returns 422 by default; the brief asks for 400 with a clear message."""
    problems = []
    for err in exc.errors():
        field = ".".join(str(p) for p in err["loc"][1:]) or "request"
        problems.append(f"{field}: {err['msg']}")
    return JSONResponse(
        status_code=400,
        content={"detail": "Invalid input - " + "; ".join(problems)},
    )


def serialize(row):
    # Money goes out as strings ("103.00") so no precision is lost in JSON.
    return {
        "id": row["id"],
        "customerId": row["customer_id"],
        "recipientId": row["recipient_id"],
        "amount": str(row["amount"]),
        "fee": str(row["fee"]),
        "total": str(row["total"]),
        "status": row["status"],
        "createdAt": row["created_at"].isoformat(),
    }


@app.get("/health")
def health():
    try:
        with get_conn() as conn:
            conn.execute("SELECT 1")
    except Exception:
        raise HTTPException(status_code=503, detail="Database unreachable")
    return {"status": "ok"}


@app.post("/transfers", status_code=201)
def create_transfer(body: TransferIn):
    if not (MIN_AMOUNT <= body.amount <= MAX_AMOUNT):
        raise HTTPException(400, "Invalid input - amount must be between 10 and 1000")

    fee = calculate_fee(body.amount)
    total = body.amount + fee

    with get_conn() as conn:
        customer = conn.execute(
            "SELECT id FROM customers WHERE id = %s", (body.customerId,)
        ).fetchone()
        if not customer:
            raise HTTPException(400, "Invalid input - customer does not exist")

        recipient = conn.execute(
            "SELECT id FROM recipients WHERE id = %s AND customer_id = %s",
            (body.recipientId, body.customerId),
        ).fetchone()
        if not recipient:
            raise HTTPException(
                400, "Invalid input - recipient does not belong to this customer"
            )

        row = conn.execute(
            """INSERT INTO transfers (customer_id, recipient_id, amount, fee, total, status)
               VALUES (%s, %s, %s, %s, %s, 'PENDING') RETURNING *""",
            (body.customerId, body.recipientId, body.amount, fee, total),
        ).fetchone()
    return serialize(row)


@app.get("/transfers/{transfer_id}")
def get_transfer(transfer_id: PathId):
    with get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM transfers WHERE id = %s", (transfer_id,)
        ).fetchone()
    if not row:
        raise HTTPException(404, "Transfer not found")
    return serialize(row)


@app.patch("/transfers/{transfer_id}/cancel")
def cancel_transfer(transfer_id: PathId):
    with get_conn() as conn:
        # One atomic UPDATE: only succeeds if the row is still PENDING,
        # so two simultaneous requests can't both cancel it.
        row = conn.execute(
            """UPDATE transfers SET status = 'CANCELLED'
               WHERE id = %s AND status = 'PENDING' RETURNING *""",
            (transfer_id,),
        ).fetchone()
        if row:
            return serialize(row)

        existing = conn.execute(
            "SELECT status FROM transfers WHERE id = %s", (transfer_id,)
        ).fetchone()
    if not existing:
        raise HTTPException(404, "Transfer not found")
    raise HTTPException(
        409, f"Only PENDING transfers can be cancelled; this one is {existing['status']}"
    )


@app.get("/customers/{customer_id}/transfers")
def list_customer_transfers(customer_id: PathId, status: Optional[str] = None):
    if status is not None:
        status = status.upper()
        if status not in VALID_STATUSES:
            raise HTTPException(
                400,
                "Invalid input - status must be one of: "
                + ", ".join(sorted(VALID_STATUSES)),
            )

    with get_conn() as conn:
        customer = conn.execute(
            "SELECT id FROM customers WHERE id = %s", (customer_id,)
        ).fetchone()
        if not customer:
            raise HTTPException(404, "Customer not found")

        query = "SELECT * FROM transfers WHERE customer_id = %s"
        params = [customer_id]
        if status:
            query += " AND status = %s"
            params.append(status)
        query += " ORDER BY created_at DESC, id DESC"
        rows = conn.execute(query, params).fetchall()
    return [serialize(r) for r in rows]