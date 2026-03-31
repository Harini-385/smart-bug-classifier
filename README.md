# 🐛 Smart Bug Report Classifier API

> A production-ready REST API that automatically classifies bug reports by **severity** and **category** using rule-based heuristics and the OpenAI API.

![Python](https://img.shields.io/badge/Python-3.11-blue?logo=python)
![FastAPI](https://img.shields.io/badge/FastAPI-0.111-green?logo=fastapi)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-15-blue?logo=postgresql)
![Docker](https://img.shields.io/badge/Docker-Compose-blue?logo=docker)
![Coverage](https://img.shields.io/badge/Coverage-90%25-brightgreen)
![License](https://img.shields.io/badge/License-MIT-yellow)

---

## 📋 Table of Contents

- [Features](#-features)
- [Tech Stack](#-tech-stack)
- [Architecture](#-architecture)
- [API Endpoints](#-api-endpoints-12-total)
- [Getting Started](#-getting-started)
- [Running Tests](#-running-tests)
- [Project Structure](#-project-structure)
- [Classification Logic](#-classification-logic)
- [Role-Based Access Control](#-role-based-access-control)

---

## ✨ Features

- **12-endpoint REST API** built with FastAPI and automatic OpenAPI docs
- **Dual classification engine** — fast rule-based keyword matching + GPT-powered AI reasoning
- **JWT authentication** with access & refresh token rotation
- **Role-based access control** — Admin, Developer, Viewer roles
- **Full CRUD** with filtering, search, and pagination
- **Batch classification** — classify up to 50 bug reports in a single request
- **Live stats dashboard** endpoint with severity/category breakdowns
- **90%+ Pytest coverage** with isolated SQLite test database
- **Dockerized** with docker-compose (app + PostgreSQL + pgAdmin)
- **Alembic migrations** for safe schema changes

---

## 🛠 Tech Stack

| Layer | Technology |
|---|---|
| Framework | FastAPI 0.111 |
| Database | PostgreSQL 15 via SQLAlchemy 2.0 |
| Migrations | Alembic |
| Auth | JWT (`python-jose`) + bcrypt (`passlib`) |
| AI | OpenAI GPT-3.5-turbo |
| Testing | Pytest + pytest-cov (90% coverage) |
| Containerization | Docker + docker-compose |
| Config | Pydantic Settings + `.env` |

---

## 🏗 Architecture

```
┌─────────────────────────────────────────────────┐
│                   FastAPI App                    │
│                                                  │
│  ┌──────────┐  ┌──────────┐  ┌───────────────┐  │
│  │  /auth   │  │  /bugs   │  │  /classify    │  │
│  │ 4 routes │  │ 5 routes │  │  2 routes     │  │
│  └──────────┘  └──────────┘  └───────────────┘  │
│                                  ┌────────────┐  │
│                                  │  /stats    │  │
│                                  │  1 route   │  │
│                                  └────────────┘  │
│                                                  │
│  ┌────────────────────────────────────────────┐  │
│  │          Classifier Service                │  │
│  │  ┌─────────────────┐  ┌─────────────────┐  │  │
│  │  │   Rule-Based    │  │   AI (OpenAI)   │  │  │
│  │  │  Keyword Match  │  │  GPT-3.5-turbo  │  │  │
│  │  └─────────────────┘  └─────────────────┘  │  │
│  └────────────────────────────────────────────┘  │
│                                                  │
│  ┌────────────────────────────────────────────┐  │
│  │         SQLAlchemy ORM + Alembic           │  │
│  └────────────────────────────────────────────┘  │
└──────────────────────┬──────────────────────────┘
                       │
              ┌────────▼────────┐
              │   PostgreSQL    │
              └─────────────────┘
```

---

## 🔌 API Endpoints (12 total)

### Authentication
| # | Method | Endpoint | Auth | Description |
|---|--------|----------|------|-------------|
| 1 | POST | `/api/v1/auth/register` | ❌ | Register a new user |
| 2 | POST | `/api/v1/auth/login` | ❌ | Login → JWT tokens |
| 3 | POST | `/api/v1/auth/refresh` | ❌ | Refresh access token |
| 4 | GET | `/api/v1/auth/me` | ✅ | Get current user info |

### Bug Reports
| # | Method | Endpoint | Role | Description |
|---|--------|----------|------|-------------|
| 5 | GET | `/api/v1/bugs/` | Any | List + filter + paginate |
| 6 | POST | `/api/v1/bugs/` | Dev/Admin | Create bug report |
| 7 | GET | `/api/v1/bugs/{id}` | Any | Get bug by ID |
| 8 | PATCH | `/api/v1/bugs/{id}` | Dev (own) / Admin | Update bug |
| 9 | DELETE | `/api/v1/bugs/{id}` | Admin | Delete bug |

### Classification
| # | Method | Endpoint | Role | Description |
|---|--------|----------|------|-------------|
| 10 | POST | `/api/v1/classify/bugs/{id}` | Dev/Admin | Classify single bug |
| 11 | POST | `/api/v1/classify/bugs/batch` | Dev/Admin | Batch classify (max 50) |

### Statistics
| # | Method | Endpoint | Auth | Description |
|---|--------|----------|------|-------------|
| 12 | GET | `/api/v1/stats/summary` | Any | Aggregated stats |

Interactive docs available at `http://localhost:8000/docs`

---

## 🚀 Getting Started

### Option 1: Docker Compose (Recommended)

```bash
# 1. Clone the repo
git clone https://github.com/your-username/smart-bug-classifier.git
cd smart-bug-classifier

# 2. Create your .env file
cp .env.example .env
# Edit .env and add your OPENAI_API_KEY (optional — falls back to rule-based)

# 3. Start all services
docker compose up --build

# 4. Access the API
open http://localhost:8000/docs
```

To also launch pgAdmin:
```bash
docker compose --profile dev up --build
# pgAdmin at http://localhost:5050  (admin@admin.com / admin)
```

### Option 2: Local Development

**Prerequisites:** Python 3.11+, PostgreSQL 15

```bash
# 1. Clone and install dependencies
git clone https://github.com/your-username/smart-bug-classifier.git
cd smart-bug-classifier
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# 2. Set up environment
cp .env.example .env
# Edit DATABASE_URL and OPENAI_API_KEY in .env

# 3. Run migrations
alembic upgrade head

# 4. Start the server
uvicorn app.main:app --reload
```

---

## 🧪 Running Tests

Tests use an in-memory SQLite database — no Postgres needed.

```bash
# Run all tests with coverage report
pytest

# Run a specific test file
pytest tests/test_classify.py -v

# Generate HTML coverage report
pytest --cov-report=html
open htmlcov/index.html
```

Coverage target is enforced at **90%** via `pytest.ini`.

---

## 📁 Project Structure

```
smart-bug-classifier/
├── app/
│   ├── main.py              # FastAPI app + middleware + router registration
│   ├── config.py            # Pydantic settings (reads .env)
│   ├── database.py          # SQLAlchemy engine + session dependency
│   ├── models/
│   │   └── bug.py           # SQLAlchemy ORM models (User, BugReport + enums)
│   ├── schemas/
│   │   ├── auth.py          # Pydantic schemas for auth endpoints
│   │   └── bug.py           # Pydantic schemas for bug endpoints
│   ├── routers/
│   │   ├── auth.py          # Endpoints 1-4: register, login, refresh, me
│   │   ├── bugs.py          # Endpoints 5-9: CRUD
│   │   ├── classify.py      # Endpoints 10-11: single + batch classify
│   │   └── stats.py         # Endpoint 12: summary stats
│   ├── services/
│   │   └── classifier.py    # Rule-based + OpenAI classifier logic
│   └── core/
│       └── security.py      # JWT helpers, password hashing, role guards
├── tests/
│   ├── conftest.py          # Fixtures, test DB, user/bug factories
│   ├── test_auth.py         # Auth endpoint tests
│   ├── test_bugs.py         # Bug CRUD tests
│   ├── test_classify.py     # Classifier unit + integration tests
│   └── test_stats.py        # Stats endpoint tests
├── alembic/                 # Database migrations
├── Dockerfile               # Multi-stage build
├── docker-compose.yml       # App + PostgreSQL + pgAdmin
├── requirements.txt
├── pytest.ini
└── .env.example
```

---

## 🤖 Classification Logic

When you call `POST /api/v1/classify/bugs/{id}`, the system:

1. **Rule-Based** (`use_ai=false`): Scans the title + description for ~60 regex patterns across severity and category keyword tables. Returns a confidence score based on hit count.

2. **AI-Powered** (`use_ai=true`, default): Sends the full bug context to GPT-3.5-turbo with a strict JSON schema prompt. Returns severity, category, confidence (0–100), and a one-line reasoning.

3. **Automatic Fallback**: If the OpenAI API key is missing or the API call fails, the system gracefully falls back to rule-based classification and notes this in the reasoning field.

### Severity Levels
| Level | Examples |
|---|---|
| `critical` | Data loss, security breach, production down, SQL injection |
| `high` | Cannot login, payment failure, service unavailable |
| `medium` | Incorrect results, intermittent failures, UI broken |
| `low` | Typos, cosmetic issues, minor UX suggestions |

### Categories
`ui` · `backend` · `performance` · `security` · `data` · `network` · `other`

---

## 🔐 Role-Based Access Control

| Action | Viewer | Developer | Admin |
|---|---|---|---|
| View bugs | ✅ | ✅ | ✅ |
| Create bug | ❌ | ✅ | ✅ |
| Edit own bug | ❌ | ✅ | ✅ |
| Edit any bug | ❌ | ❌ | ✅ |
| Delete bug | ❌ | ❌ | ✅ |
| Classify bug | ❌ | ✅ | ✅ |
| View stats | ✅ | ✅ | ✅ |

---

## 📝 Example Usage

```bash
# 1. Register
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"dev@example.com","username":"dev","password":"pass1234","role":"developer"}'

# 2. Login
TOKEN=$(curl -s -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"dev","password":"pass1234"}' | jq -r '.access_token')

# 3. Create a bug report
BUG_ID=$(curl -s -X POST http://localhost:8000/api/v1/bugs/ \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"title":"Login gives 500 error","description":"Users cannot login, every attempt returns 500"}' | jq -r '.id')

# 4. Classify it (rule-based, no API key needed)
curl -X POST "http://localhost:8000/api/v1/classify/bugs/$BUG_ID?use_ai=false" \
  -H "Authorization: Bearer $TOKEN"

# 5. View stats
curl http://localhost:8000/api/v1/stats/summary \
  -H "Authorization: Bearer $TOKEN"
```

---

## License

MIT
