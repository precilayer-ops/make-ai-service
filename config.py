import os
from typing import Optional
from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def get_env_file() -> str:
    """Determine which .env file to load based on INSTANCE, NODE_ENV, or ENVIRONMENT."""
    node_env = os.getenv("NODE_ENV", os.getenv("ENVIRONMENT", "")).strip().lower()
    if node_env in ("development", "dev"):
        dev_file = os.path.join(BASE_DIR, ".env.development")
        if os.path.exists(dev_file):
            return dev_file
    elif node_env in ("production", "prod"):
        prod_file = os.path.join(BASE_DIR, ".env.production")
        if os.path.exists(prod_file):
            return prod_file

    env = os.getenv("INSTANCE", os.getenv("NODE_ENV", "local")).lower()
    if "pipl" in env:
        target = os.path.join(BASE_DIR, ".env.pipl")
    elif "ndcs" in env:
        target = os.path.join(BASE_DIR, ".env.ndcs")
    else:
        target = os.path.join(BASE_DIR, ".env")
    if os.path.exists(target):
        return target
    for fallback in (".env.development", ".env", ".env.example"):
        candidate = os.path.join(BASE_DIR, fallback)
        if os.path.exists(candidate):
            return candidate
    return os.path.join(BASE_DIR, ".env.example")


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=get_env_file(),
        env_file_encoding="utf-8",
        extra="ignore"
    )

    # Server settings
    PORT: int = 4006
    HOST: str = "0.0.0.0"
    INSTANCE_NAME: str = "PIPL"
    ENVIRONMENT: str = "development"
    LOG_LEVEL: str = "info"
    JWT_KEY: str = ""
    ALLOWED_ORIGINS: Optional[str] = None

    # Google Gemini AI (optional fallback / legacy direct provider)
    GEMINI_API_KEY: str = ""
    GEMINI_FLASH_MODEL: str = "gemini-3.1-flash-lite"
    GEMINI_PRO_MODEL: str = "gemini-4-argon"

    # Amazon Bedrock (Primary AWS-native AI inference in ap-south-1)
    AI_PROVIDER_MODE: str = "auto"  # 'auto', 'fast', 'engineering', 'bedrock', or 'gemini'
    BEDROCK_AWS_REGION: str = "ap-south-1"
    BEDROCK_AWS_ACCESS_KEY_ID: Optional[str] = None
    BEDROCK_AWS_SECRET_ACCESS_KEY: Optional[str] = None
    BEDROCK_USE_IAM_ROLE: bool = False  # Set True on EC2 Prod with IAM Instance Role
    BEDROCK_FAST_MODEL: str = "in.anthropic.claude-haiku-4-5-20251001-v1:0"
    BEDROCK_ENG_MODEL: str = "global.anthropic.claude-sonnet-4-6"
    BEDROCK_FALLBACK_MODEL: str = "apac.amazon.nova-lite-v1:0"

    # AWS Credentials (S3 / Quaoar buckets)
    AWS_REGION: str = "ap-south-1"
    AWS_ACCESS_KEY_ID: Optional[str] = None
    AWS_SECRET_ACCESS_KEY: Optional[str] = None
    S3_QUOTATION_BUCKET: Optional[str] = Field(
        default=None,
        validation_alias=AliasChoices("S3_QUOTATION_BUCKET", "AWS_USER_FILE_BUCKET_NAME"),
    )
    S3_QUAOAR_BUCKET: Optional[str] = Field(
        default=None,
        validation_alias=AliasChoices("S3_QUAOAR_BUCKET", "AWS_S3_QUAOAR_BUCKET_NAME"),
    )

    # Database URIs & Optional Explicit DB Names (100% Read-Only on MAKE, SC, MES)
    MAKE_MONGO_URI: str = Field(
        default="mongodb://localhost:27017/make?readPreference=secondaryPreferred",
        validation_alias=AliasChoices("MAKE_MONGO_URI", "ERP_MONGO_URI"),
    )
    SC_MONGO_URI: Optional[str] = "mongodb://localhost:27017/sc?readPreference=secondaryPreferred"
    MES_MONGO_URI: str = "mongodb://localhost:27017/mes?readPreference=secondaryPreferred"
    AI_CHAT_MONGO_URI: str = "mongodb://localhost:27017/ai_service"
    MAKE_DB_NAME: Optional[str] = Field(
        default=None,
        validation_alias=AliasChoices("MAKE_DB_NAME", "ERP_DB_NAME"),
    )
    SC_DB_NAME: Optional[str] = None
    MES_DB_NAME: Optional[str] = None
    AI_CHAT_DB_NAME: Optional[str] = None

    @property
    def ERP_MONGO_URI(self) -> str:
        return self.MAKE_MONGO_URI

    @property
    def ERP_DB_NAME(self) -> Optional[str]:
        return self.MAKE_DB_NAME

    # Quaoar CAD Microservice
    QUAOAR_URL: str = "http://localhost:4004"


settings = Settings()
