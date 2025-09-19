from sqlalchemy import Column, String, Boolean, Integer
from app.db.session import Base

class Provider(Base):
    __tablename__ = "providers"

    id = Column(Integer, primary_key=True, autoincrement=True)
    provider_id = Column(String, unique=True, index=True, nullable=False, comment="Unique string identifier for the provider (e.g., 'openai')")
    display_name = Column(String, nullable=False, comment="Human-readable name for the UI (e.g., 'OpenAI')")
    api_base_url = Column(String, nullable=False, comment="The base URL for API requests")
    model_catalog_url = Column(String, nullable=True, comment="Optional URL to fetch the list of available models")
    is_active = Column(Boolean, default=True, comment="Flag to enable or disable the provider")