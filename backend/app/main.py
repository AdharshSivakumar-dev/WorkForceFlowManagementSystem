import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.core.database import init_db

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan - runs on startup and shutdown."""
    logger.info("Starting WorkforceFlow Management System...")
    init_db()
    logger.info("Database tables initialized successfully.")
    yield
    logger.info("Shutting down WorkforceFlow Management System...")


app = FastAPI(
    title="WorkforceFlow Management System",
    description="Enterprise Workforce Flow Management System API",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
from app.routers import auth, employees, departments, dashboard, attendance, leaves  # noqa: E402
from app.routers import notifications, chat, documents, reports, activities, attrition  # noqa: E402

app.include_router(auth.router)
app.include_router(employees.router)
app.include_router(departments.router)
app.include_router(dashboard.router)
app.include_router(attendance.router)
app.include_router(leaves.router)
app.include_router(notifications.router)
app.include_router(chat.router)
app.include_router(documents.router)
app.include_router(reports.router)
app.include_router(activities.router)
app.include_router(attrition.router)


@app.get("/")
def root():
    return {
        "name": settings.APP_NAME,
        "version": "1.0.0",
        "status": "running",
        "docs": "/docs",
    }


@app.get("/health")
def health_check():
    return {"status": "healthy"}
