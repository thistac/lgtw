"""
Defines the routes for the user interface (UI).

This router handles serving the main HTML page of the application.
"""
from fastapi import APIRouter, Request, Depends
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.services import provider_service

router = APIRouter()

# The directory path is relative to the project root where the server is started.
# With the src/ layout, we must include 'src/' in the path.
templates = Jinja2Templates(directory="src/app/templates")

@router.get("/")
def read_root(request: Request, db: Session = Depends(get_db)):
    """
    Renders the main page with a list of available providers.
    """
    providers = provider_service.get_all_providers(db)
    return templates.TemplateResponse("index.html", {"request": request, "providers": providers})