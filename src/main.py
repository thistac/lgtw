"""
Main application file for the LLM Gateway.

This file initializes the FastAPI application, sets up database connections,
mounts static files, and includes all the API and UI routers.
"""
import logging
import uvicorn
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager
from rich.logging import RichHandler

from app.core.config import settings
from app.db.session import engine, Base
from app.api.v1.endpoints import chat, credential, providers, openai_compatible
from app.ui import routes as ui_routes

# Configure logging with RichHandler for beautiful, colored output
logging.basicConfig(
    level="NOTSET",  # Set the root logger level to the lowest
    format="%(message)s",
    datefmt="[%X]",
    handlers=[RichHandler(rich_tracebacks=True, show_path=False)]
)

# Set the level for our application's logger based on the .env file
logger = logging.getLogger(__name__)
logger.setLevel(settings.LOG_LEVEL.upper())

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan manager.
    
    Actions here are executed on startup and shutdown.
    Currently, it ensures that all database tables are created on startup.
    """
    logger.info("Application startup: Creating database tables...")
    Base.metadata.create_all(bind=engine)
    yield

app = FastAPI(
    title="LLM Gateway",
    description="A simple gateway to centralize and manage interactions with various Large Language Models.",
    lifespan=lifespan)

# Mount static files
app.mount("/static", StaticFiles(directory="src/app/static"), name="static")

# Include routers
app.include_router(ui_routes.router, tags=["UI"])
app.include_router(chat.router, prefix="/api/v1/chat", tags=["Chat"])
app.include_router(credential.router, prefix="/api/v1/credentials", tags=["Credentials"])
app.include_router(providers.router, prefix="/api/v1/providers", tags=["Providers"])

# OpenAI-compatible endpoint for tools like Open WebUI
app.include_router(openai_compatible.router, prefix="/api/v1/openai", tags=["OpenAI-Compatible"])

@app.get("/health", tags=["Health"])
def health_check():
    """A simple health check endpoint to confirm the API is running."""
    return {"status": "ok"}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True, reload_delay=1, workers=1)