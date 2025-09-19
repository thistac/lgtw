from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from app.db.session import get_db
from app.schemas import provider as provider_schema
from app.services import provider_service

router = APIRouter()

@router.post("", response_model=provider_schema.ProviderInDB, status_code=status.HTTP_201_CREATED)
def create_provider(provider: provider_schema.ProviderCreate, db: Session = Depends(get_db)):
    db_provider = provider_service.get_provider(db, provider_id=provider.provider_id)
    if db_provider:
        raise HTTPException(status_code=400, detail=f"Provider '{provider.provider_id}' already registered.")
    return provider_service.create_provider(db=db, provider=provider)

@router.get("", response_model=List[provider_schema.ProviderInDB])
def read_providers(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    return provider_service.get_all_providers(db, skip=skip, limit=limit)

@router.get("/{provider_id}", response_model=provider_schema.ProviderInDB)
def read_provider(provider_id: str, db: Session = Depends(get_db)):
    db_provider = provider_service.get_provider(db, provider_id=provider_id)
    if db_provider is None:
        raise HTTPException(status_code=404, detail="Provider not found")
    return db_provider

@router.put("/{provider_id}", response_model=provider_schema.ProviderInDB)
def update_provider(provider_id: str, provider: provider_schema.ProviderUpdate, db: Session = Depends(get_db)):
    db_provider = provider_service.update_provider(db, provider_id=provider_id, provider_update=provider)
    if db_provider is None:
        raise HTTPException(status_code=404, detail="Provider not found")
    return db_provider

@router.delete("/{provider_id}", response_model=provider_schema.ProviderInDB)
def delete_provider(provider_id: str, db: Session = Depends(get_db)):
    db_provider = provider_service.delete_provider(db, provider_id=provider_id)
    if db_provider is None:
        raise HTTPException(status_code=404, detail="Provider not found")
    return db_provider