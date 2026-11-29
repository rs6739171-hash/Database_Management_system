# 🛒 Database Management System (E-Commerce Backend API)

An asynchronous, production-ready RESTful API backend built with **FastAPI**, **SQLModel**, **PostgreSQL (asyncpg)**, **Redis**, and **Alembic**. Designed using a clean layered architecture separating API routers, dependency injection, generic service layers, Pydantic schemas, and SQLModel entities.

---

## 🚀 Features

- **Asynchronous Architecture**: High-performance async database operations using SQLAlchemy 2.0 / SQLModel with `asyncpg`, plus async Redis via `redis.asyncio`.
- **Generic Layered Service Design**:
  - `BaseService[T]` (`app/services/base.py`): Shared async CRUD primitives (`_get`, `_add`, `_update`, `_delete`).
  - `UserService[T]` (`app/services/user.py`): Shared registration, email lookup, `bcrypt` password hashing, and JWT issuance.
  - Entity Services: `ProductService`, `SellerService`, and `PartnerService` / `DeliveryPartnerService`.
- **Role-Based JWT Auth & Redis Token Blacklisting**:
  - Separate OAuth2 Bearer schemes for **Sellers** (`/seller/login`) and **Delivery Partners** (`/delivery-partner/login`).
  - JWTs include a unique `jti` claim checked against a Redis blacklist on protected requests and revoked on logout.
- **UUID Primary Keys & Relational Modeling**:
  - `Product`, `Seller`, and `DeliveryPartner` use UUID primary keys with SQLModel relationships.
- **Product Management**: Protected CRUD operations (`GET`, `POST`, `PATCH`, `DELETE`) scoped to authenticated sellers.
- **Delivery Partner Management**: Partner signup, login, and profile/capacity updates (`serviceable_zip_codes`, `max_handling_capacity`).
- **Database Migrations & Startup Initialization**: Async Alembic migrations (`migrations/`) alongside automatic table creation via FastAPI's `lifespan` handler.
- **Automated Async Test Suite**: Isolated `pytest` suite running against in-memory SQLite (`aiosqlite`) with mocked Redis blacklisting.

---

## 🛠️ Tech Stack

| Technology | Purpose |
| :--- | :--- |
| **FastAPI** | Modern, high-performance web framework for building APIs |
| **SQLModel & SQLAlchemy** | Async ORM combining SQLAlchemy 2.0 and Pydantic |
| **PostgreSQL (`asyncpg`)** | Primary relational database (compatible with Supabase, AWS RDS, local Postgres) |
| **Alembic** | Asynchronous database schema migrations |
| **Redis (`redis.asyncio`)** | JWT `jti` token blacklisting for logout/revocation |
| **PyJWT & Passlib (`bcrypt`)** | JWT authentication and secure password hashing |
| **Pydantic v2 & Pydantic-Settings** | Request/response validation and `.env` configuration |
| **Pytest, pytest-asyncio & aiosqlite** | Asynchronous API testing |
| **uv** | Fast Python package and environment manager |

---

## 📂 Project Structure

```text
Database_Management_system/
├── app/
│   ├── api/
│   │   ├── routers/
│   │   │   ├── __init__.py           # Aggregates seller, product, and delivery partner routers
│   │   │   ├── delivery_partner.py   # Delivery partner endpoints (/delivery-partner)
│   │   │   ├── product.py            # Product CRUD endpoints (/product)
│   │   │   └── sellers.py            # Seller auth & dashboard endpoints (/seller)
│   │   ├── dependencies.py           # Dependency injection (DB sessions, JWT auth, services)
│   │   └── __init__.py
│   ├── core/
│   │   ├── security.py               # OAuth2PasswordBearer schemes for seller & partner
│   │   └── __init__.py
│   ├── database/
│   │   ├── models.py                 # SQLModel entities (User, Seller, DeliveryPartner, Product)
│   │   ├── reddis.py                 # Async Redis client & JTI blacklist helpers
│   │   ├── session.py                # Async engine, sessionmaker, and create_db_table
│   │   └── __init__.py
│   ├── schema/
│   │   ├── delivery_partner.py       # Delivery partner Pydantic schemas
│   │   ├── models.py                 # Product Pydantic schemas (Create, Read, Update)
│   │   └── seller.py                 # Seller Pydantic schemas (Create, Read)
│   ├── services/
│   │   ├── base.py                   # Generic BaseService[T] CRUD layer
│   │   ├── user.py                   # Generic UserService[T] auth & user helpers
│   │   ├── product.py                # ProductService business logic
│   │   ├── seller.py                 # SellerService business logic
│   │   ├── partner.py                # PartnerService business logic
│   │   ├── delivery_partner.py       # DeliveryPartnerService
│   │   └── __init__.py
│   ├── config.py                     # Pydantic Settings (DB, Redis, JWT configuration)
│   ├── utils.py                      # JWT encode/decode helpers
│   └── __init__.py
├── migrations/                       # Async Alembic environment & versioned migrations
│   ├── versions/
│   └── env.py
├── tests/                            # Async pytest suite
│   ├── conftest.py
│   ├── test_delivery_partner.py
│   ├── test_products.py
│   └── test_sellers.py
├── alembic.ini                       # Alembic configuration
├── main.py                           # FastAPI application entrypoint with lifespan
├── pyproject.toml                    # Dependencies and pytest/pyright settings
├── .env.example                      # Template for environment variables
└── README.md
```

---

## ⚙️ Environment Configuration

Create a `.env` file in the project root from `.env.example`:

```bash
cp .env.example .env
```

Define the following variables:

```env
POSTGRES_USER=your_postgres_username
POSTGRES_PASSWORD=your_postgres_password
POSTGRES_SERVER=your_host_or_ip
POSTGRES_PORT=5432
POSTGRES_DB=your_database_name

REDIS_URL=redis://default:password@host:port

JWT_SECRET=your_jwt_secret_key
JWT_ALGORITHM=HS256
```

---

## 📦 Getting Started

### 1. Prerequisites
- **Python 3.12+**
- [uv](https://docs.astral.sh/uv/) (recommended) or `pip`

### 2. Installation

Clone the repository and install dependencies:
```bash
git clone <repository_url>
cd Database_Management_system
uv sync
```

*(Or with standard `venv`/`pip`):*
```bash
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install -e .
```

### 3. Database Migrations (Alembic)

Apply existing migrations to your PostgreSQL database:
```bash
uv run alembic upgrade head
```

Generate a new migration after modifying SQLModel models:
```bash
uv run alembic revision --autogenerate -m "describe your change"
```

### 4. Run the Application

Start the development server:
```bash
uv run fastapi dev main.py
```

Or with Uvicorn:
```bash
uv run uvicorn main.py:app --reload
```

The server will start at `http://127.0.0.1:8000`.

---

## 📖 API Documentation

Interactive documentation is automatically generated when the server is running:

- **Swagger UI**: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
- **ReDoc**: [http://127.0.0.1:8000/redoc](http://127.0.0.1:8000/redoc)

### Summary of Endpoints

#### Sellers (`/seller`)
| Method | Endpoint | Auth | Description |
| :--- | :--- | :---: | :--- |
| `POST` | `/seller/signup` | Public | Register a new seller (bcrypt hashed password) |
| `POST` | `/seller/login` | Public | Authenticate seller and return JWT Bearer token |
| `GET` | `/seller/dashboard` | Seller JWT | View authenticated seller details |
| `GET` | `/seller/logout` | Seller JWT | Blacklist current token `jti` in Redis |

#### Delivery Partners (`/delivery-partner`)
| Method | Endpoint | Auth | Description |
| :--- | :--- | :---: | :--- |
| `POST` | `/delivery-partner/signup` | Public | Register a new delivery partner |
| `POST` | `/delivery-partner/login` | Public | Authenticate delivery partner and return JWT |
| `POST` | `/delivery-partner/` | Partner JWT | Update serviceable zip codes / handling capacity |

#### Products (`/product`)
| Method | Endpoint | Auth | Description |
| :--- | :--- | :---: | :--- |
| `GET` | `/product/?id={uuid}` | Seller JWT | Retrieve product details by UUID |
| `POST` | `/product/` | Seller JWT | Create a new product linked to the seller |
| `PATCH` | `/product/?id={uuid}` | Seller JWT | Partially update an existing product |
| `DELETE` | `/product/?id={uuid}` | Seller JWT | Delete a product by UUID |

---

## 🧪 Running Tests

Run the asynchronous test suite using `pytest`:

```bash
uv run pytest
```

*(Tests run against an isolated in-memory SQLite database with mocked Redis blacklisting so no production data is modified.)*

---

## 📄 License

This project is licensed under the [MIT License](LICENSE).
