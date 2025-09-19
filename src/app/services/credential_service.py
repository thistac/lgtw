import logging
from sqlalchemy.orm import Session
from app.models.credential import Credential
from app.schemas.credential import CredentialCreate, CredentialUpdate
from app.core.security import encrypt_data, decrypt_data
from app.services import provider_service

logger = logging.getLogger(__name__)

def get_credential(db: Session, provider_id: str) -> str | None:
    """
    Retrieves and decrypts an API key for a given provider.
    Returns the decrypted key or None if not found.
    """
    credential = db.query(Credential).filter(Credential.provider_id == provider_id).first()
    if credential:
        # Use getattr to explicitly access the instance attribute's value.
        # This helps Pylance understand we're passing a string, not a Column object.
        encrypted_key_value = getattr(credential, "encrypted_key")
        return decrypt_data(encrypted_key_value)
    return None

def get_configured_provider_ids(db: Session) -> list[str]:
    """Returns a list of all provider IDs that have a credential configured."""
    credentials = db.query(Credential.provider_id).all()
    return [c.provider_id for c in credentials]

def create_credential(db: Session, cred: CredentialCreate) -> Credential:
    """Creates a new credential in the database."""
    # Validate that the provider exists
    provider = provider_service.get_provider(db, provider_id=cred.provider_id)
    if not provider:
        raise ValueError(f"Provider '{cred.provider_id}' not found.")

    # Validate that a credential for this provider doesn't already exist
    existing_credential = db.query(Credential).filter(Credential.provider_id == cred.provider_id).first()
    if existing_credential:
        raise ValueError(f"Credential for provider '{cred.provider_id}' already exists. Use update instead.")

    encrypted_key = encrypt_data(cred.api_key)
    db_credential = Credential(provider_id=cred.provider_id, encrypted_key=encrypted_key)
    db.add(db_credential)
    db.commit()
    db.refresh(db_credential)
    logger.info(f"Successfully created credential for provider '{cred.provider_id}'.")
    return db_credential

def update_credential(db: Session, provider_id: str, cred_update: CredentialUpdate) -> Credential:
    """Updates an existing credential in the database."""
    db_credential = db.query(Credential).filter(Credential.provider_id == provider_id).first()
    if not db_credential:
        raise ValueError(f"Credential for provider '{provider_id}' not found.")

    encrypted_key = encrypt_data(cred_update.api_key)
    setattr(db_credential, 'encrypted_key', encrypted_key)
    db.commit()
    db.refresh(db_credential)
    logger.info(f"Successfully updated credential for provider '{provider_id}'.")
    return db_credential

def delete_credential(db: Session, provider_id: str):
    """Deletes a credential from the database."""
    db_credential = db.query(Credential).filter(Credential.provider_id == provider_id).first()
    if db_credential:
        db.delete(db_credential)
        db.commit()
        logger.info(f"Successfully deleted credential for provider '{provider_id}'.")
    # No error is raised if not found, as DELETE is idempotent.