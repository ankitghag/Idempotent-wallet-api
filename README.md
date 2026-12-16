# Idempotent Wallet Transfer API

A modular-monolith payment and wallet transfer service built to explore **idempotency**, **concurrency control**, and **transactional integrity** under simulated network retries and race conditions.

**Tech Stack:** Python, FastAPI, PostgreSQL (Neon), SQLAlchemy 2 (Async), Alembic, pytest, Locust

---

## Core Problem & Engineering Design

In payment systems, network timeouts and client retries can easily cause duplicate charges or double-spending. This project implements strict invariants to ensure money moves at most once per logical operation:

- **Idempotency & Payload Fingerprinting:** Every transfer requires an `Idempotency-Key` stored alongside a request payload fingerprint. Identical retries safely replay the original response; reusing a key with modified parameters (e.g., different amount or recipient) is rejected with a conflict error.
- **Concurrency & Double-Spend Prevention:** Combines database-level unique constraints with row-level locking (SELECT ... FOR UPDATE) inside atomic transactions so two concurrent transfers from the same wallet run one after another and cannot spend the same balance twice.
- **Transactional Wallet State:** Validates currency matching, sufficient balances, and wallet existence before atomically debiting and crediting accounts in a single database transaction.
- **Schema & API Discipline:** Uses versioned **Alembic** migrations for schema evolution, **Pydantic** for strict request/response contracts, and **FastAPI** dependency injection for scoped async database sessions.

## Verification & Load Testing

- **Concurrency & Edge-Case Suite (`pytest` + `pytest-asyncio`):** Automated tests covering idempotent retries, payload mismatch conflicts, insufficient funds, and simultaneous transfer race conditions.
- **Load Simulation (`Locust`):** Workload scripts in `load_tests/` used to observe throughput, tail latency, and lock contention under concurrent traffic.

## Repository Layout

```text
app/
  api/                 Shared API router
  core/                Environment configuration and settings
  db/                  SQLAlchemy declarative base and async session setup
  modules/
    wallets/           Wallet model, schemas, routes, and service logic
    transfers/         Transfer model, schemas, routes, and service logic
alembic/               Versioned database migrations
tests/                 Integration and concurrent race-condition tests
load_tests/            Locust workload scripts and performance notes


## Run locally

1. Install dependencies with `uv sync --group dev`.
2. Put your Neon PostgreSQL connection string in `.env` as `DATABASE_URL`. The URL should use the `postgresql+asyncpg://` SQLAlchemy driver scheme and the SSL settings required by your Neon connection details. Keep `.env` private and out of Git.
3. Apply the database migrations:

   ```powershell
   uv run alembic upgrade head
   ```

4. Start the API:

   ```powershell
   uv run fastapi dev app/main.py
   ```

The API routes are under `/api/v1`. Interactive API documentation is available at `/docs` while the server is running.

## Example API flow

Create two wallets with `POST /api/v1/wallets`:

```json
{"owner_id":"customer-123","currency":"USD"}
```

Then submit a transfer to `POST /api/v1/transfers`, providing an `Idempotency-Key` header:

```json
{
  "source_wallet_id": "<source-wallet-uuid>",
  "destination_wallet_id": "<destination-wallet-uuid>",
  "amount": "5.0000"
}
```

## Run tests

```powershell
uv run pytest -v
```

## Run a bounded load test


```powershell
uv run locust -f load_tests/locustfile.py --host http://127.0.0.1:8000 --users 10 --spawn-rate 1 --run-time 2m --headless --stop-timeout 10
```




