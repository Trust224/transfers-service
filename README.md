# Wiremit Transfers Service

A small transfers service: customers send USD to saved recipients.
Fee is 3% of the amount (minimum USD 2.00). The customer pays amount + fee.
Amounts must be between USD 10 and USD 1,000.

**Stack:** Python 3.12, FastAPI, PostgreSQL 16, pytest, Docker, GitHub Actions.

## Where I focused and why
I focused on the **backend and the database**: constraints that protect the data
(status list, amount range, `total = amount + fee`, and a composite foreign key so a
transfer can only use a recipient that belongs to the same customer), plus thorough
API tests. I also set up Docker and CI so the service runs the same everywhere.
(I did not build a web or mobile screen.)

## Start the service
Requires Docker Desktop.

```
cp .env.example .env        # Windows PowerShell: copy .env.example .env
docker compose up --build
```

- API docs (try the endpoints): http://localhost:8000/docs
- Health check: http://localhost:8000/health

The database is created from `db/schema.sql` and `db/seed.sql` on first start.
To reset to fresh sample data: `docker compose down -v` then `docker compose up --build`.

## Run the tests
The tests use the real database with the sample data loaded.

```
docker compose up -d
docker compose exec api python -m pytest
```

Or locally: create a virtualenv, `pip install -r requirements.txt`,
keep the database running, then `python -m pytest`.

## Endpoints
| Endpoint | Behaviour |
|---|---|
| `GET /health` | `{"status":"ok"}`, or 503 if the database is unreachable |
| `POST /transfers` | Validates input, calculates fee/total, saves as PENDING, returns 201. 400 on invalid input |
| `GET /transfers/{id}` | One transfer, or 404 |
| `PATCH /transfers/{id}/cancel` | Cancels a PENDING transfer. 409 if not PENDING, 404 if missing |
| `GET /customers/{id}/transfers` | Newest first, optional `?status=` filter |

## SQL
- `db/schema.sql`: tables, constraints, indexes
- `db/seed.sql`: 4 customers, 5 recipients, 10 transfers (mixed statuses and dates)
- `db/queries.sql`: the three required queries

## Task 2: the bugs in the original `calculate_fee`
1. `0.3` is 30%, not 3%. It should be `0.03`.
2. `fee == 2` compares instead of assigning, so the minimum fee never applied.
3. `round(fee)` rounds to whole dollars and loses the cents. It should round to 2 decimal places.
4. Floats are unsafe for money, so the fixed version uses `Decimal`.

## Assumptions
- Customer authentication is out of scope.
- A missing customer or a recipient belonging to someone else on `POST /transfers` returns 400 (invalid input). `GET /customers/{id}/transfers` returns 404 for an unknown customer.
- Money is returned as strings (`"103.00"`) to avoid float precision problems.
- Amounts with more than 2 decimal places are rejected.
- Query (b) leaves out FAILED and CANCELLED transfers because that money did not move.
- Cancelling uses one atomic `UPDATE ... WHERE status = 'PENDING'`, so two simultaneous requests cannot both cancel a transfer.
- Validation errors return 400 instead of FastAPI's default 422.
- `.env.example` has a placeholder password. Never commit a real `.env`.

## Not finished / what I would do next
- Database migrations (for example Alembic) instead of plain SQL files.
- A connection pool instead of one connection per request.
- Tests that use a separate, throwaway database so they never touch dev data.
- Authentication, and an endpoint to move transfers from PENDING to PAID/FAILED.
- Pagination on the customer transfers list.
- Structured logging and an idempotency key on `POST /transfers`, to prevent duplicate transfers on retries.
- A simple web page that uses the API.