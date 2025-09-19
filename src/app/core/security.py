from cryptography.fernet import Fernet
from fastapi import HTTPException

from app.core.config import settings


def get_fernet():
    """Initializes and returns a Fernet instance for encryption."""
    if not settings.ENCRYPTION_KEY:
        raise HTTPException(status_code=500, detail="ENCRYPTION_KEY is not configured.")
    return Fernet(settings.ENCRYPTION_KEY)


def encrypt_data(data: str) -> str:
    """Encrypts a string and returns it as a string."""
    fernet = get_fernet()
    encrypted_data = fernet.encrypt(data.encode('utf-8'))
    return encrypted_data.decode('utf-8')


def decrypt_data(encrypted_data: str) -> str:
    """Decrypts a string and returns it as a string."""
    fernet = get_fernet()
    decrypted_data = fernet.decrypt(encrypted_data.encode('utf-8'))
    return decrypted_data.decode('utf-8')