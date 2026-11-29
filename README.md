# 🛒 Database Management System (AsadullahAIShip Backend API)

An asynchronous RESTful delivery & inventory management API built with **FastAPI**, **SQLModel**, **PostgreSQL (`asyncpg`)**, **Redis**, **Celery**, and **Alembic**, following the layered architecture of the [FastAPI-and-Backend-Development-Course](https://github.com/AsadullahShehbaz/FastAPI-and-Backend-Development-Course) backend (excluding Docker/deployment).

---

## 🚀 Features

- **Generic Layered Services**:
  - `BaseService[T]` (`app/services/base.py`): Shared async CRUD primitives (`_get`, `_add`, `_update`, `_delete`).
  - `UserService[T]` (`app/services/user.py`): Registration, email lookup, `bcrypt` hashing, JWT issuance, email verification, and password reset tokens.
  - Entity Services: `SellerService`, `DeliveryPartnerService` (`PartnerService`), `ProductService`, `ProductEventService`, and `NotificationService`.
- **Order Timeline & Event Tracking**:
  - `ProductEvent` records every status transition (`placed`, `in_transit`, `out_for_delivery`, `delivered`, `cancelled`) with zip code location and descriptions.
  - HTML tracking page rendered via Jinja2 (`GET /product/track`).
- **Delivery Partner Assignment & Capacity Management**:
  - Many-to-many `Location` ↔ `DeliveryPartner` (`ServiceableLocationLink`) plus zip code capacity checks (`current_handling_capacity`), raising `406 Not Acceptable` (`DeliveryPartnerNotAvailable`) when unavailable.
- **Product Tags & Customer Reviews**:
  - Many-to-many `Tag` ↔ `Product` (`ProductTag`, seeded automatically from `TagName` enum).
  - Signed URL-safe review links (`itsdangerous`) serving an HTML rating form (`GET /product/review`) and storing `Review` ratings (`POST /product/review`).
- **Role-Based JWT Auth, Email Verification & Password Reset**:
  - Separate OAuth2 Bearer schemes for Sellers and Delivery Partners with Redis `jti` blacklisting on logout.
  - Email verification (`/verify`) and HTML password reset flows (`/forgot_password`, `/reset_password_form`, `/reset_password`).
- **Background Mail & Access Logging**:
  - Celery worker tasks (`app/worker/tasks.py`) with `fastapi-mail` HTML templates (`app/templates/`), gracefully logging in dev when `MAIL_SERVER` is not configured.
- **Custom Exceptions, Middleware & Docs**:
  - Global domain exception handlers (`app/core/exception.py`), CORS + `X-Process-Time` timing middleware, Swagger UI (`/docs`), ReDoc (`/redoc`), and Scalar (`/scalar`).

---

## 🛠️ Tech Stack

| Technology | Purpose |
| :--- | :--- |
| **FastAPI & Scalar** | Web API framework, Swagger UI, ReDoc, and Scalar OpenAPI documentation |
| **SQLModel & SQLAlchemy 2.0** | Async ORM combining Pydantic v2 and SQLAlchemy (`asyncpg` for PostgreSQL) |
| **Alembic** | Asynchronous database schema migrations |
| **Redis (`redis.asyncio`)** | JWT `jti` token blacklisting and Celery message broker/backend |
| **Celery & FastAPI-Mail** | Background email notifications with Jinja2 HTML templates |
| **PyJWT, Passlib (`bcrypt`) & itsdangerous** | JWT auth, password hashing, and signed verification/reset/review tokens |
| **Pytest, pytest-asyncio & aiosqlite** | Isolated async API test suite |
| **uv** | Python package and environment manager |

---

## 📂 Project Structure

```text
Database_Management_system/
├── app/
│   ├── api/
│   │   ├── routers/
│   │   │   ├── __init__.py           # Aggregates seller, product, and delivery partner routers
│   │   │   ├── delivery_partner.py   # Delivery partner endpoints (/delivery-partner)
│   │   │   ├── product.py            # Product, event, tag, review & track endpoints (/product)
│   │   │   └── sellers.py            # Seller auth, verify & password reset endpoints (/seller)
│   │   └── dependencies.py           # Session, JWT auth, Actor & Service dependencies
│   ├── core/
│   │   ├── exception.py              # Domain exceptions & global FastAPI exception handlers
│   │   └── security.py               # OAuth2PasswordBearer schemes for seller & partner
│   ├── database/
│   │   ├── models.py                 # SQLModel entities (Product, ProductEvent, Review, Tag, Location, Seller, DeliveryPartner)
│   │   ├── reddis.py                 # Async Redis client & JTI blacklist helpers
│   │   └── session.py                # Async engine, sessionmaker, table creation & tag seeding
│   ├── schema/
│   │   ├── delivery_partner.py       # Delivery partner schemas
│   │   ├── models.py                 # Product, Event, Tag, and Review schemas
│   │   └── seller.py                 # Seller schemas
│   ├── services/
│   │   ├── base.py                   # Generic BaseService[T]
│   │   ├── user.py                   # Generic UserService[T]
│   │   ├── seller.py                 # SellerService
│   │   ├── delivery_partner.py       # DeliveryPartnerService
│   │   ├── partner.py                # Alias re-exporting DeliveryPartnerService
│   │   ├── product_event.py          # ProductEventService & notification triggers
│   │   ├── product.py                # ProductService (CRUD, cancel, tags, reviews)
│   │   └── notification.py           # NotificationService wrapper
│   ├── templates/                    # Jinja2 HTML email, tracking, review & password reset templates
│   ├── worker/
│   │   └── tasks.py                  # Celery app & email/logging tasks
│   ├── config.py                     # App, DB, Security & Mail Pydantic Settings
│   └── utils.py                      # JWT & URL-safe serializer utilities + template paths
├── migrations/                       # Async Alembic migrations
├── tests/                            # Async pytest test suite (28 tests)
├── alembic.ini
├── main.py                           # FastAPI app with lifespan, middleware, exception handlers & Scalar docs
├── pyproject.toml
├── .env.example
└── README.md
```

---

## ⚙️ Environment Configuration

Copy `.env.example` to `.env` and fill in your credentials:

```env
APP_NAME=AsadullahAIShip
APP_DOMAIN=localhost:8000

POSTGRES_USER=your_postgres_username
POSTGRES_PASSWORD=your_postgres_password
POSTGRES_SERVER=your_host_or_ip
POSTGRES_PORT=5432
POSTGRES_DB=your_database_name

REDIS_URL=redis://localhost:6379

JWT_SECRET=your_jwt_secret_key
JWT_ALGORITHM=HS256

# Optional SMTP settings for FastAPI-Mail + Celery
MAIL_USERNAME=
MAIL_PASSWORD=
MAIL_FROM=noreply@example.com
MAIL_PORT=587
MAIL_SERVER=
MAIL_FROM_NAME=AsadullahAIShip
```

---

## 📦 Getting Started

```bash
uv sync
uv run alembic upgrade head
uv run fastapi dev main.py
```

Optional Celery worker (when using SMTP mail tasks asynchronously):
```bash
uv run celery -A app.worker.tasks worker --loglevel=info
```

---

## 📖 API Documentation & Endpoints

- **Swagger UI**: `http://127.0.0.1:8000/docs`
- **Scalar Docs**: `http://127.0.0.1:8000/scalar`
- **ReDoc**: `http://127.0.0.1:8000/redoc`

### Sellers (`/seller`)
| Method | Endpoint | Auth | Description |
| :--- | :--- | :---: | :--- |
| `POST` | `/seller/signup` | Public | Register seller & dispatch verification email |
| `POST` | `/seller/login` | Public | Authenticate seller and return JWT |
| `GET` | `/seller/dashboard` | Seller JWT | View authenticated seller details |
| `GET` | `/seller/logout` | Seller JWT | Blacklist current token `jti` in Redis |
| `GET` | `/seller/verify` | Public | Verify seller email using signed token |
| `GET` | `/seller/forgot_password` | Public | Send password reset email link |
| `GET`/`POST` | `/seller/reset_password_form` / `/seller/reset_password` | Public | Render & process HTML password reset |

### Delivery Partners (`/delivery-partner`)
| Method | Endpoint | Auth | Description |
| :--- | :--- | :---: | :--- |
| `POST` | `/delivery-partner/signup` | Public | Register partner with serviceable zip codes & capacity |
| `POST` | `/delivery-partner/login` | Public | Authenticate partner and return JWT |
| `POST` | `/delivery-partner/` | Partner JWT | Update serviceable zip codes or capacity |
| `GET` | `/delivery-partner/dashboard` | Partner JWT | View authenticated partner details |
| `GET` | `/delivery-partner/logout` | Partner JWT | Blacklist current token `jti` in Redis |
| `GET` | `/delivery-partner/verify` | Public | Verify partner email using signed token |
| `GET`/`POST` | `/delivery-partner/forgot_password` / `reset_password*` | Public | Partner password reset flow |

### Products, Events, Tags & Reviews (`/product`)
| Method | Endpoint | Auth | Description |
| :--- | :--- | :---: | :--- |
| `POST` | `/product/` | Seller JWT | Create product, auto-assign partner, record `placed` event |
| `GET` | `/product/?id={uuid}` / `/product/{id}` | Seller JWT / Public | Retrieve product with timeline, seller & tags |
| `PATCH` | `/product/?id={uuid}` | Seller or Partner JWT | Update product fields (seller) or shipment status/location (partner) |
| `GET` | `/product/cancel?id={uuid}` | Seller JWT | Cancel order & record `cancelled` event |
| `DELETE` | `/product/?id={uuid}` | Seller JWT | Delete product and cascade timeline/reviews |
| `POST`/`DELETE` | `/product/tag` | Seller JWT | Attach or detach `TagName` on a product |
| `GET` | `/product/tagged` | Public | List all products with a given `TagName` |
| `GET` | `/product/track?id={uuid}` | Public | HTML order tracking timeline page |
| `GET`/`POST` | `/product/review` | Signed Token | HTML review form & rating submission |

### General
| Method | Endpoint | Auth | Description |
| :--- | :--- | :---: | :--- |
| `GET` | `/` | Public | Health/UUID endpoint returning a generated UUID |
| `GET` | `/scalar` | Public | Interactive Scalar API reference UI |

---

## 🧪 Running Tests

Run the asynchronous test suite using `pytest`:

```bash
uv run pytest
```

Tests run against an isolated in-memory SQLite database (`sqlite+aiosqlite:///:memory:`) with mocked Redis blacklisting and access logging, dropping all tables automatically after each test so no test data persists.

---

## 📄 License

This project is licensed under the [MIT License](LICENSE).
