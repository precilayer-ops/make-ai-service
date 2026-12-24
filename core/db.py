from datetime import datetime
import logging
from typing import Any, Optional, Set
from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from pymongo import MongoClient, ReadPreference
from config import settings

logger = logging.getLogger("make_ai_service.db")


def serialize_mongo(obj: Any) -> Any:
    """Convert MongoDB BSON types (ObjectId, datetime) into JSON-serializable values."""
    if isinstance(obj, ObjectId):
        return str(obj)
    if isinstance(obj, datetime):
        return obj.isoformat()
    if isinstance(obj, list):
        return [serialize_mongo(item) for item in obj]
    if isinstance(obj, dict):
        return {k: serialize_mongo(v) for k, v in obj.items()}
    return obj


class ReadOnlySecurityViolation(Exception):
    """Raised when any code attempts an unauthorized write operation on a read-only database."""
    pass


class ReadOnlyCollectionProxy:
    """
    Hard-boundary proxy intercepting any write, update, replace, or delete operations.
    Enforces the strict rule: NO WRITE OPERATIONS ALLOWED.
    Works identically for both async Motor and synchronous PyMongo collections.
    """
    FORBIDDEN_OPERATIONS: Set[str] = {
        "insert_one", "insert_many",
        "update_one", "update_many",
        "replace_one",
        "delete_one", "delete_many",
        "find_one_and_update", "find_one_and_replace", "find_one_and_delete",
        "drop", "drop_index", "drop_indexes",
        "bulk_write", "rename", "create_index", "create_indexes",
    }

    def __init__(self, collection: Any, db_name: str):
        self._collection = collection
        self._db_name = db_name

    @property
    def name(self) -> str:
        return self._collection.name

    def _blocked_fn(self, name: str):
        def forbidden_write(*args, **kwargs):
            err_msg = (
                f"[SECURITY VIOLATION - HARD RULE ENFORCED] "
                f"Write operation '{name}' was BLOCKED on read-only database '{self._db_name}.{self._collection.name}'. "
                f"Only READ operations (find, find_one, aggregate, count_documents) are permitted."
            )
            logger.error(err_msg)
            raise ReadOnlySecurityViolation(err_msg)
        return forbidden_write

    def __getattr__(self, name: str) -> Any:
        if name in self.FORBIDDEN_OPERATIONS:
            return self._blocked_fn(name)
        return getattr(self._collection, name)

    def __getitem__(self, name: str) -> Any:
        if name in self.FORBIDDEN_OPERATIONS:
            return self._blocked_fn(name)
        return getattr(self._collection, name)


class ReadOnlyDatabaseProxy:
    """
    Wraps an AsyncIOMotorDatabase or PyMongo Database so that all collection accesses
    are automatically intercepted and secured by ReadOnlyCollectionProxy.
    """
    def __init__(self, database: Any):
        self._database = database

    @property
    def name(self) -> str:
        return self._database.name

    def on_primary(self) -> "ReadOnlyDatabaseProxy":
        """The same database read from the primary, as the MES and MAKE apps read it. A collection read without a sort
        comes back in the primary's order, which a report that keeps the last of two matching rows depends on."""
        return ReadOnlyDatabaseProxy(self._database.with_options(read_preference=ReadPreference.PRIMARY))

    def __getitem__(self, collection_name: str) -> ReadOnlyCollectionProxy:
        coll = self._database[collection_name]
        return ReadOnlyCollectionProxy(coll, self._database.name)

    def __getattr__(self, name: str) -> Any:
        if name in ("drop_collection", "create_collection", "command"):
            def forbidden_ddl(*args, **kwargs):
                raise ReadOnlySecurityViolation(
                    f"[SECURITY VIOLATION] Database operation '{name}' is strictly forbidden on '{self._database.name}'."
                )
            return forbidden_ddl

        attr = getattr(self._database, name)
        if hasattr(attr, "find") and hasattr(attr, "insert_one"):
            return ReadOnlyCollectionProxy(attr, self._database.name)
        return attr


def _resolve_db(client: Any, explicit_name: Optional[str], default_pipl: str, default_ndcs: str):
    """Resolve database using explicit config name, URI default DB, or instance default."""
    if explicit_name and explicit_name.strip():
        return client[explicit_name.strip()]
    try:
        return client.get_default_database()
    except Exception:
        fallback = default_ndcs if "ndcs" in settings.INSTANCE_NAME.lower() else default_pipl
        return client[fallback]


class DatabaseManager:
    def __init__(self):
        self.erp_client: Optional[AsyncIOMotorClient] = None
        self.sc_client: Optional[AsyncIOMotorClient] = None
        self.mes_client: Optional[AsyncIOMotorClient] = None
        self.ai_client: Optional[AsyncIOMotorClient] = None

        # Synchronous PyMongo clients for AI function-calling tools
        self._sync_erp_client: Optional[MongoClient] = None
        self._sync_sc_client: Optional[MongoClient] = None
        self._sync_mes_client: Optional[MongoClient] = None

        # Protected read-only proxies
        self.erp_db: Optional[ReadOnlyDatabaseProxy] = None
        self.sc_db: Optional[ReadOnlyDatabaseProxy] = None
        self.mes_db: Optional[ReadOnlyDatabaseProxy] = None

        # AI Chat Database (Read-write for chat history, messages, and uploaded context)
        self.ai_db: Optional[AsyncIOMotorDatabase] = None

    def _get_sync_proxy(
        self,
        client_attr: str,
        uri: Optional[str],
        explicit_name: Optional[str],
        default_pipl: str,
        default_ndcs: str,
        label: str,
    ) -> ReadOnlyDatabaseProxy:
        """Create/reuse a synchronous PyMongo client wrapped in ReadOnlyDatabaseProxy."""
        if not uri or not uri.strip():
            raise ValueError(f"{label} MongoDB URI is not configured.")
        client = getattr(self, client_attr, None)
        if client is None:
            client = MongoClient(
                uri,
                serverSelectionTimeoutMS=5000,
                readPreference="secondaryPreferred",
            )
            setattr(self, client_attr, client)
            logger.info(f"Initialized read-only synchronous {label} MongoClient.")
        raw_db = _resolve_db(client, explicit_name, default_pipl, default_ndcs)
        return ReadOnlyDatabaseProxy(raw_db)

    def get_sync_erp_db(self) -> ReadOnlyDatabaseProxy:
        """Return a strictly read-only synchronous PyMongo proxy for MAKE (ERP) tools."""
        return self._get_sync_proxy(
            "_sync_erp_client",
            settings.MAKE_MONGO_URI,
            settings.MAKE_DB_NAME,
            "pipl-make-local",
            "ndcs-make-local",
            "MAKE",
        )

    def get_sync_sc_db(self) -> ReadOnlyDatabaseProxy:
        """Return a strictly read-only synchronous PyMongo proxy for Supply Chain (SC) tools."""
        return self._get_sync_proxy(
            "_sync_sc_client",
            settings.SC_MONGO_URI or settings.MAKE_MONGO_URI,
            settings.SC_DB_NAME,
            "pipl-sc-local",
            "ndcs-sc-local",
            "SC",
        )

    def get_sync_mes_db(self) -> ReadOnlyDatabaseProxy:
        """Return a strictly read-only synchronous PyMongo proxy for MES tools."""
        return self._get_sync_proxy(
            "_sync_mes_client",
            settings.MES_MONGO_URI,
            settings.MES_DB_NAME,
            "precilayer-manage-local",
            "precilayer-mes-dev",
            "MES",
        )

    async def connect(self):
        """Initialize connection pools and create required indexes on AI Chat store."""
        try:
            # 1. MAKE (ERP) Database (Strictly READ-ONLY query pool)
            if settings.MAKE_MONGO_URI:
                self.erp_client = AsyncIOMotorClient(
                    settings.MAKE_MONGO_URI,
                    maxPoolSize=20,
                    minPoolSize=2,
                    serverSelectionTimeoutMS=5000,
                )
                raw_erp_db = _resolve_db(
                    self.erp_client,
                    settings.MAKE_DB_NAME,
                    "pipl-make-local",
                    "ndcs-make-local",
                )
                self.erp_db = ReadOnlyDatabaseProxy(raw_erp_db)
                logger.info(f"Connected to MAKE (ERP) MongoDB database: {self.erp_db.name} [STRICT READ-ONLY ENFORCED]")

            # 2. SC (Supply Chain) Database (Strictly READ-ONLY query pool for suppliers, RFQs, POs)
            if settings.SC_MONGO_URI:
                self.sc_client = AsyncIOMotorClient(
                    settings.SC_MONGO_URI,
                    maxPoolSize=20,
                    minPoolSize=2,
                    serverSelectionTimeoutMS=5000,
                )
                raw_sc_db = _resolve_db(
                    self.sc_client,
                    settings.SC_DB_NAME,
                    "pipl-sc-local",
                    "ndcs-sc-local",
                )
                self.sc_db = ReadOnlyDatabaseProxy(raw_sc_db)
                logger.info(f"Connected to SC MongoDB database: {self.sc_db.name} [STRICT READ-ONLY ENFORCED]")

            # 3. MES Database (Strictly READ-ONLY query pool)
            if settings.MES_MONGO_URI:
                self.mes_client = AsyncIOMotorClient(
                    settings.MES_MONGO_URI,
                    maxPoolSize=20,
                    minPoolSize=2,
                    serverSelectionTimeoutMS=5000,
                )
                raw_mes_db = _resolve_db(
                    self.mes_client,
                    settings.MES_DB_NAME,
                    "precilayer-mes-dev",
                    "precilayer-mes-dev",
                )
                self.mes_db = ReadOnlyDatabaseProxy(raw_mes_db)
                logger.info(f"Connected to MES MongoDB database: {self.mes_db.name} [STRICT READ-ONLY ENFORCED]")

            # 4. AI Service Database (Read-write for chat history, saved quotes, cache)
            if settings.AI_CHAT_MONGO_URI:
                self.ai_client = AsyncIOMotorClient(
                    settings.AI_CHAT_MONGO_URI,
                    maxPoolSize=20,
                    minPoolSize=2,
                    serverSelectionTimeoutMS=5000,
                )
                self.ai_db = _resolve_db(
                    self.ai_client,
                    settings.AI_CHAT_DB_NAME,
                    "pipl-ai-service-local",
                    "ndcs-ai-service-local",
                )
                await self.ai_db["conversations"].create_index([("user_id", 1), ("updated_at", -1)], background=True)
                await self.ai_db["messages"].create_index([("conversation_id", 1), ("created_at", 1)], background=True)
                await self.ai_db["audit_logs"].create_index([("user_id", 1), ("created_at", -1)], background=True)
                await self.ai_db["audit_logs"].create_index([("created_at", -1)], background=True)
                logger.info(f"Connected to AI Chat MongoDB database: {self.ai_db.name} (indexes ensured)")

        except Exception as e:
            logger.error(f"Error connecting to MongoDB: {str(e)}")

    async def disconnect(self):
        """Close all connection pools."""
        for attr in ("erp_client", "sc_client", "mes_client", "ai_client", "_sync_erp_client", "_sync_sc_client", "_sync_mes_client"):
            client = getattr(self, attr, None)
            if client:
                client.close()
                setattr(self, attr, None)
        logger.info("All MongoDB connection pools closed.")


db_manager = DatabaseManager()
