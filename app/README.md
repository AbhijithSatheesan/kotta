# Kotta

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115%2B-009688?logo=fastapi&logoColor=white)
![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-2.0-D71F00?logo=sqlalchemy&logoColor=white)
![Database](https://img.shields.io/badge/DB-SQLite%20%7C%20PostgreSQL-336791?logo=postgresql&logoColor=white)

**Kotta** is a multi-tenant virtual currency and append-only ledger microservice built with **FastAPI** and **SQLAlchemy**.

It decouples virtual economy accounting from core product applications and fiat payment gateways. Instead of embedding balance columns and transaction logic inside a monolith, client platforms (such as [Respawn Nation](https://respawnnation.site/)) delegate virtual currency definitions, wallet provisioning, and immutable transaction history to Kotta over an authenticated REST API.

---

## Why Kotta? (Design Philosophy)

* **Bounded-Context Separation:** Payment gateways (e.g., Razorpay, Stripe) authorize real-money fiat checkouts; Kotta acts strictly as the system of record for virtual currencies (`GL`, `RE`, `RET`, `RES`) and user balances.
* **Two-Plane Security Architecture:**
  * **Control Plane (Bearer JWT):** Tenant organizations register, authenticate, create custom currencies, define `UserGroup` isolation buckets, and provision `Application` credentials.
  * **Ledger Plane (`X-API-KEY` + `X-API-SECRET`):** Application backends authenticate machine-to-machine requests via custom headers. Kotta derives `client_id`, `user_group_id`, and permitted currencies directly from the verified `Application` record—preventing callers from spoofing tenant or group IDs in request bodies.
* **Minor-Unit Integer Math:** Every balance and ledger entry is stored as a `BigInteger` in minor units (e.g., `500` represents `5.00` when `decimals=2`), eliminating floating-point rounding errors.
* **Immutable Append-Only Accounting:** Past `LedgerEntry` rows are never mutated or deleted. Every balance change appends signed entries grouped by a shared `transaction_id`.
* **Idempotent by Design:** Compound unique constraints on `(client_id, idempotency_key, entry_type)` ensure safe retries when webhooks or network calls time out.
* **Checkpoint-Ready Balance Calculation:** Each `Wallet` stores `base_amount` alongside `last_checkpoint_entry_id`, allowing live balances to resolve as `base_amount + SUM(entries after checkpoint)` without scanning unbounded historical rows.

---

## End-to-End Integration Flow

1. **Tenant Onboarding (Control Plane):** A platform registers a `Client` account, logs in for a JWT, creates its virtual currencies, defines a `UserGroup`, and provisions an `Application`—receiving a public `api_key` (`kotta_pk_...`) and a one-time bcrypt-hashed `api_secret` (`kotta_sk_...`).
2. **Fiat Top-Up or Reward (Client Backend -> Kotta):** When a user buys coins via a payment gateway or wins a match on the client platform, the client backend calls Kotta's Ledger Plane with `X-API-KEY`, `X-API-SECRET`, and an `Idempotency-Key`.
3. **Lazy Provisioning & Atomic Commit:** Kotta verifies that the requested currency is active on that `Application`, gets-or-creates the `EndUser` (scoped to `application.user_group_id`) and `Wallet`, locks the wallet row, validates funds on debits, and commits the immutable `LedgerEntry`.

---

## Project Structure

```text
kotta/
├── app/
│   ├── api/
│   │   ├── deps.py           # JWT (get_current_client) & API Key/Secret (get_current_application) guards
│   │   ├── client.py         # Client tenant registration
│   │   ├── auth.py           # Client JWT authentication
│   │   ├── currency.py       # Custom currency creation
│   │   ├── user_group.py     # User bucket creation, listing & suspension
│   │   └── application.py    # App provisioning, currency linking, suspension & secret rotation
│   ├── core/
│   │   ├── config.py         # Environment settings & JWT configuration
│   │   ├── database.py       # SQLAlchemy engine, SessionLocal & get_db dependency
│   │   ├── security.py       # Bcrypt hashing, PyJWT tokens & kotta_pk_/kotta_sk_ credential generators
│   │   └── admin.py          # SQLAdmin dashboard (/admin) with read-only LedgerEntry view
│   ├── models/
│   │   ├── __init__.py       # Central model registry for SQLAlchemy mapper resolution
│   │   ├── client.py         # Tenant organization & status enum
│   │   ├── currency.py       # Virtual currency definitions & decimal precision
│   │   ├── user_group.py     # Client-scoped user segmentation buckets
│   │   ├── application.py    # Application credentials & ApplicationCurrency permissions
│   │   ├── end_user.py       # External user mapping (external_id + user_group_id)
│   │   ├── wallet.py         # Per-user, per-currency balance & checkpoint state
│   │   └── ledger_entry.py   # Append-only signed transaction log
│   ├── schemas/              # Pydantic v2 request & response contracts
│   └── main.py               # FastAPI app initialization, router mounting & SQLAdmin setup
├── .env
└── README.md
```

---

## Data Model

| Model | Key Fields | Responsibility |
| :--- | :--- | :--- |
| **`Client`** | `id` (UUID), `company_name`, `email`, `password`, `status` | Top-level tenant organization (`active`, `inactive`, `pending`). |
| **`Currency`** | `id` (UUID), `code`, `client_id`, `name`, `symbol`, `decimals`, `is_active` | Virtual currency specification (global when `client_id` is null, or tenant-scoped). |
| **`UserGroup`** | `id`, `client_id`, `name`, `description`, `is_active` | Isolation boundary separating distinct user pools under one tenant. |
| **`Application`** | `id`, `client_id`, `user_group_id`, `name`, `api_key`, `hashed_api_secret`, `is_active` | Machine-to-machine API consumer bound to one `UserGroup`. |
| **`ApplicationCurrency`** | `application_id`, `currency_code`, `is_active` | Per-app allowlist enabling or suspending individual currencies. |
| **`EndUser`** | `id`, `client_id`, `user_group_id`, `external_id`, `is_active` | Maps the calling platform's user ID into Kotta without requiring PII. |
| **`Wallet`** | `id`, `client_id`, `end_user_id`, `currency_code`, `base_amount`, `last_checkpoint_entry_id` | Holds checkpointed minor-unit balance per user and currency. |
| **`LedgerEntry`** | `id`, `client_id`, `application_id`, `wallet_id`, `transaction_id`, `entry_type`, `amount`, `idempotency_key`, `meta_data` | Immutable signed entries (`CREDIT`, `DEBIT`, `TRANSFER_OUT`, `TRANSFER_IN`). |

---

## Quickstart

### 1. Create Virtual Environment & Install Dependencies
```bash
python -m venv .venv
source .venv/bin/activate
pip install fastapi "uvicorn[standard]" sqlalchemy "pydantic[email]" pyjwt bcrypt python-dotenv sqladmin itsdangerous "psycopg[binary]"
```

### 2. Configure Environment Variables
Create a `.env` file in the root directory:
```env
SECRET_KEY="replace-with-a-strong-random-secret"
```

### 3. Run the Development Server
```bash
uvicorn app.main:app --reload
```

* **Swagger UI (Interactive Docs):** `http://127.0.0.1:8000/docs`
* **SQLAdmin Dashboard:** `http://127.0.0.1:8000/admin` (includes a read-only `Ledger Entries` inspector)

---

## API Reference

### Health Check
| Method | Endpoint | Auth | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/` | None | Service health check (`{"status": "online", "message": "API is running"}`). |

### Control Plane (Tenant Management)
| Method | Endpoint | Auth | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/clients/register` | None | Register a new `Client` organization (`201 Created`). |
| `POST` | `/client/login` | None | Authenticate with email/password and obtain a Bearer JWT. |
| `POST` | `/currencies` | Bearer JWT | Create a custom virtual currency (`code` normalized to uppercase). |
| `POST` | `/user-groups` | Bearer JWT | Create a `UserGroup` for segmenting end users. |
| `GET` | `/user-groups` | Bearer JWT | List all user groups belonging to the authenticated client. |
| `PATCH` | `/user-groups/{group_id}/suspend` | Bearer JWT | Suspend a user group (immediately blocks linked applications). |
| `POST` | `/applications` | Bearer JWT | Create an `Application`, link currencies, and return `api_key` + one-time `api_secret`. |
| `GET` | `/applications` | Bearer JWT | List client applications (`api_secret` is never returned after creation). |
| `POST` | `/applications/{app_id}/rotate-secret` | Bearer JWT | Invalidate the current secret hash and return a new one-time `api_secret`. |
| `PATCH` | `/applications/{app_id}/suspend` | Bearer JWT | Suspend an application immediately. |
| `PATCH` | `/applications/{app_id}/currencies/{currency_code}/suspend` | Bearer JWT | Suspend a single currency on an application without disabling the app. |

---

## Example Payloads

### Provision an Application (`POST /applications`)
**Headers:** `Authorization: Bearer <access_token>`

```json
{
  "name": "Respawn Nation Web",
  "user_group_id": 1,
  "currency_codes": ["GL", "RE", "RES"]
}
```

**Response (`201 Created`):**
```json
{
  "id": 2,
  "client_id": "25e3f32b-144f-4012-bb33-f70cb66da172",
  "user_group_id": 1,
  "name": "Respawn Nation Web",
  "api_key": "kotta_pk_7rtPDJwvtE-6HhPc7XHKOP8hW1UXW8kg",
  "api_secret": "kotta_sk_mJmLQOLSqO5-oxxorFk1q88cvabO4WUBOBGLDgQH7wc",
  "is_active": true,
  "created_at": "2026-11-17T15:45:40",
  "currency_links": [
    { "currency_code": "GL", "is_active": true },
    { "currency_code": "RE", "is_active": true },
    { "currency_code": "RES", "is_active": true }
  ]
}
```
> **Note:** `api_secret` is hashed with `bcrypt` before persistence and is only returned once upon creation or via `POST /applications/{app_id}/rotate-secret`.

### Ledger Plane Authentication Headers
All runtime wallet and transaction endpoints authenticate via `get_current_application`:
```http
X-API-KEY: kotta_pk_7rtPDJwvtE-6HhPc7XHKOP8hW1UXW8kg
X-API-SECRET: kotta_sk_mJmLQOLSqO5-oxxorFk1q88cvabO4WUBOBGLDgQH7wc
```

---

## Roadmap & PostgreSQL Migration Checklist

### Upcoming Ledger Plane Endpoints
* [ ] `POST /ledger/entries` — Atomic `CREDIT` and `DEBIT` execution with `Idempotency-Key`, lazy `EndUser`/`Wallet` provisioning, and `with_for_update()` balance locking.
* [ ] `POST /ledger/transfers` — Atomic peer-to-peer transfers (`TRANSFER_OUT` + `TRANSFER_IN`) under a shared `transaction_id`.
* [ ] `GET /users/{external_id}/wallets` — Live wallet balances across active currencies for an external user.
* [ ] `GET /users/{external_id}/transactions` — Paginated immutable ledger history for an external user.
* [ ] `PATCH /users/{external_id}/suspend` — Freeze an external user across all wallets.

### Checklist Before Switching SQLite -> PostgreSQL
1. **Align `client_id` Foreign Keys:** Update `Application.client_id` and `UserGroup.client_id` from `Integer` to `String(36)` to match `Client.id` UUID strings.
2. **Add `unique=True` on `Currency.code`:** PostgreSQL requires referenced foreign key columns (`ApplicationCurrency.currency_code`, `Wallet.currency_code`) to have an explicit `UNIQUE` constraint.
3. **Conditional Engine `connect_args`:** Load `DATABASE_URL` from `.env` and pass `connect_args={"check_same_thread": False}` only when the URL starts with `sqlite`.