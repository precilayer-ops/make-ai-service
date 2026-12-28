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
    # Optional. Secret the MES server signs its short-lived assistant tokens with; empty = MES logins are not accepted.
    MES_AI_JWT_KEY: str = ""
    # Your own computer only: with ENVIRONMENT=development, calls without a sign-in are treated as an admin. Never set it on a server.
    ALLOW_ANON_DEV: bool = False
    ALLOWED_ORIGINS: Optional[str] = None

    # Amazon Bedrock (AWS-native AI inference in ap-south-1)
    AI_PROVIDER_MODE: str = "auto"  # 'auto', 'fast', 'engineering', or 'bedrock'
    BEDROCK_AWS_REGION: str = "ap-south-1"
    BEDROCK_AWS_ACCESS_KEY_ID: Optional[str] = None
    BEDROCK_AWS_SECRET_ACCESS_KEY: Optional[str] = None
    BEDROCK_USE_IAM_ROLE: bool = False  # Set True on EC2 Prod with IAM Instance Role
    BEDROCK_FAST_MODEL: str = "qwen.qwen3-235b-a22b-2507-v1:0"
    BEDROCK_ENG_MODEL: str = "qwen.qwen3-vl-235b-a22b"
    BEDROCK_FALLBACK_MODEL: str = "mistral.mistral-large-3-675b-instruct"

    # Per-1M-token USD prices by model-id substring, e.g. '{"mistral":[0.5,1.5],"qwen":[0.2,0.9]}'. Checked before the built-in table.
    MODEL_PRICING_JSON: str = ""
    BEDROCK_READ_TIMEOUT_S: int = 120   # long answers from large models can exceed boto3's 60 s default
    BEDROCK_CONNECT_TIMEOUT_S: int = 5
    BEDROCK_MAX_ATTEMPTS: int = 3       # adaptive retry backs off on throttling before we fail over

    # CAD estimator ancillary time model. PLACEHOLDERS until the shop supplies real figures (override via env).
    EST_HOLE_MIN: float = 0.25          # minutes per drilled/tapped hole (drill + retract average)
    EST_TOOL_CHANGE_SEC: float = 8.0    # seconds per tool change
    EST_SETUP_FLIP_MIN: float = 3.0     # minutes per part for each extra setup (flip / re-clamp)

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
