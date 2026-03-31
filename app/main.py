from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import get_settings
from app.database import Base, engine
from app.routers import auth, bugs, classify, stats

settings = get_settings()

# Create all tables on startup (use Alembic for production migrations)
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="""
## Smart Bug Report Classifier API

A production-ready REST API that automatically classifies bug reports by **severity** and **category**
using rule-based heuristics and the OpenAI API.

### Features
- 🔐 JWT authentication with role-based access control (Admin / Developer / Viewer)
- 🤖 AI-powered + rule-based classification with confidence scores
- 📋 Full CRUD for bug reports with filtering & pagination
- 📊 Real-time statistics dashboard endpoint
- 🐳 Fully Dockerized with docker-compose

### Roles
| Role | Permissions |
|------|------------|
| Admin | Full access — CRUD on all bugs, batch ops |
| Developer | Create / edit own bugs, classify |
| Viewer | Read-only access |
""",
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routers — all under /api/v1
PREFIX = "/api/v1"
app.include_router(auth.router, prefix=PREFIX)
app.include_router(bugs.router, prefix=PREFIX)
app.include_router(classify.router, prefix=PREFIX)
app.include_router(stats.router, prefix=PREFIX)


@app.get("/", tags=["Health"])
def root():
    return {"message": f"Welcome to {settings.app_name} v{settings.app_version}", "docs": "/docs"}


@app.get("/health", tags=["Health"])
def health_check():
    return JSONResponse({"status": "healthy", "version": settings.app_version})
