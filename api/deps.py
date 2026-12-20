import logging
import time
from typing import Any, Dict, Optional

import jwt
from fastapi import Header, HTTPException, Query, Security, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from config import settings
from core.identity import set_current_user

logger = logging.getLogger("make_ai_service.api.deps")

security = HTTPBearer(auto_error=False)


def decode_jwt_payload(token: str) -> Dict[str, Any]:
    """Cryptographically verify HS256 JWT signature (via JWT_KEY) and validate expiration."""
    # Some frontend login paths store Token via JSON.stringify(token), wrapping it in literal quotes.
    token = (token or "").strip().strip('"').strip("'")
    secret = (settings.JWT_KEY or "").strip()
    if not secret:
        logger.error("JWT_KEY is not configured; cannot verify authorization tokens.")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Authentication verification is not configured on this server.",
        )

    is_dev = settings.ENVIRONMENT.lower() == "development"
    try:
        # Always verify the HMAC-SHA256 signature.
        # In development only, tolerate already-expired tokens with a warning to avoid breaking stale local browser sessions.
        payload = jwt.decode(
            token,
            secret,
            algorithms=["HS256"],
            options={"verify_signature": True, "verify_exp": not is_dev},
        )
        if is_dev and payload.get("exp") is not None:
            now_ts = time.time()
            if now_ts > float(payload["exp"]):
                logger.warning(
                    f"JWT token expired at {payload['exp']} (now {now_ts}), permitted in development environment."
                )
        return payload
    except jwt.ExpiredSignatureError:
        logger.warning("Rejected expired JWT token.")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authorization token has expired. Please log in again.",
        )
    except jwt.PyJWTError as e:
        logger.warning(f"Failed to verify JWT token: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or malformed authorization token.",
        )


def _mes_user_from_token(token: str) -> Optional[Dict[str, Any]]:
    """A MES-signed assistant token (HS256, MES_AI_JWT_KEY, claims source=mes, username, role). None when it is not one."""
    secret = (settings.MES_AI_JWT_KEY or "").strip()
    if not secret:
        return None
    token = (token or "").strip().strip('"').strip("'")
    try:
        payload = jwt.decode(token, secret, algorithms=["HS256"], options={"require": ["exp"]})
    except jwt.PyJWTError:
        return None  # not a MES token (or expired): fall through to the MAKE check, which rejects it properly
    if payload.get("source") != "mes" or not payload.get("username"):
        return None
    return {
        "id": "mes:" + str(payload["username"]),
        "email": payload.get("email", ""),
        "userType": "mes",
        "role": str(payload.get("role") or "").lower(),
        "username": str(payload["username"]),
        "name": payload.get("name", ""),
        "source": "mes",
    }


async def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Security(security),
    user_id_query: Optional[str] = Query(default=None, alias="user_id"),
    x_user_id: Optional[str] = Header(default=None, alias="X-User-Id"),
) -> Dict[str, Any]:
    """
    Validate incoming user identity and administrator privilege.
    Extracts claims from verified Bearer JWT payload, with development-only fallbacks when unauthenticated.
    """
    if credentials and credentials.credentials:
        mes_user = _mes_user_from_token(credentials.credentials)
        if mes_user:
            set_current_user(mes_user)
            return mes_user
        payload = decode_jwt_payload(credentials.credentials)
        user_type = payload.get("userType") or payload.get("role")

        # Enforce explicit admin privilege (missing role claim must never silently elevate)
        if str(user_type or "").lower() != "admin":
            logger.warning(f"Unauthorized access attempt by userType='{user_type}'")
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access restricted: Administrator privileges required.",
            )

        user_id = str(
            payload.get("_id")
            or payload.get("id")
            or payload.get("userId")
            or payload.get("email")
            or ""
        ).strip()
        if not user_id:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid authorization token: missing user identifier claim.",
            )

        user = {
            "id": user_id,
            "email": payload.get("email", ""),
            "userType": "admin",
            "name": payload.get("name", ""),
            "source": "make",
        }
        set_current_user(user)
        return user

    # Development-only fallbacks (strictly blocked in non-development environments)
    if settings.ENVIRONMENT.lower() == "development":
        fallback_id = x_user_id or user_id_query or "default_user"
        user = {
            "id": fallback_id,
            "email": "",
            "userType": "admin",
            "name": f"Dev User ({fallback_id})",
            "username": fallback_id,  # lets "my ..." questions be tried locally with X-User-Id: anil_yadav
            "source": "dev",
        }
        set_current_user(user)
        return user

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Authentication required. Please provide a valid Bearer token.",
    )
