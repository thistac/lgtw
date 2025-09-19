from sqlalchemy.orm import Session
from typing import List, Optional

from app.models.provider import Provider
from app.schemas.provider import ProviderCreate, ProviderUpdate

def get_provider(db: Session, provider_id: str) -> Optional[Provider]:
    """
    Retrieves a provider from the database by its string identifier.
    """
    return db.query(Provider).filter(Provider.provider_id == provider_id).first()

def get_all_providers(db: Session, skip: int = 0, limit: int = 100) -> List[Provider]:
    return db.query(Provider).offset(skip).limit(limit).all()

def create_provider(db: Session, provider: ProviderCreate) -> Provider:
    db_provider = Provider(**provider.model_dump())
    db.add(db_provider)
    db.commit()
    db.refresh(db_provider)
    return db_provider

def update_provider(db: Session, provider_id: str, provider_update: ProviderUpdate) -> Optional[Provider]:
    db_provider = get_provider(db, provider_id)
    if db_provider:
        update_data = provider_update.model_dump(exclude_unset=True)
        for key, value in update_data.items():
            setattr(db_provider, key, value)
        db.commit()
        db.refresh(db_provider)
    return db_provider

def delete_provider(db: Session, provider_id: str) -> Optional[Provider]:
    db_provider = get_provider(db, provider_id)
    if db_provider:
        db.delete(db_provider)
        db.commit()
    return db_provider