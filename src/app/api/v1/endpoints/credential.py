from fastapi import APIRouter, Depends, status, HTTPException
from sqlalchemy.orm import Session
from typing import List

from app.db.session import get_db
from app.schemas.credential import CredentialCreate, CredentialUpdate, CredentialRead
from app.services import credential_service

router = APIRouter()

@router.get("", response_model=List[str], summary="List Configured Providers")
def list_providers(db: Session = Depends(get_db)):
    """
    Get a list of all providers that have an API key configured in the database.
    """
    return credential_service.get_configured_provider_ids(db)

@router.post("", response_model=CredentialRead, status_code=status.HTTP_201_CREATED, summary="Create a new Credential")
def create_credential(
    cred: CredentialCreate, 
    db: Session = Depends(get_db)
):
    """
    Create a new API key for a registered provider.
    - Fails if the provider does not exist (404).
    - Fails if a credential for this provider already exists (400).
    """
    try:
        return credential_service.create_credential(db=db, cred=cred)
    except ValueError as e:
        # Distinguish between "not found" and "already exists"
        if "not found" in str(e):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
        else:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

@router.put("/{provider_id}", response_model=CredentialRead, summary="Update an existing Credential")
def update_credential(provider_id: str, cred_update: CredentialUpdate, db: Session = Depends(get_db)):
    """
    Update the API key for an existing credential.
    """
    try:
        return credential_service.update_credential(db=db, provider_id=provider_id, cred_update=cred_update)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))

@router.delete("/{provider_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Delete a Credential")
def delete_credential(provider_id: str, db: Session = Depends(get_db)):
    """
    Delete the credential for a specific provider.
    """
    credential_service.delete_credential(db=db, provider_id=provider_id)