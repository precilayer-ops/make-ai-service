"""Admin metrics & token usage reporting endpoints backed by ai_db['audit_logs']."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status

from api.deps import get_current_user
from config import settings
from core.db import db_manager
from core.llm_router import llm_router

router = APIRouter(prefix="/metrics", tags=["AI Usage & Token Metrics"])


@router.get(
    "/health",
    summary="Get live AI service health under /api/v1/ai/metrics/health",
)
async def get_ai_service_health(
    current_user: Dict[str, Any] = Depends(get_current_user),
) -> Dict[str, Any]:
    """Return read-only DB connectivity and Bedrock model configuration for the Admin AI Dashboard."""
    return {
        "status": "healthy",
        "instance": settings.INSTANCE_NAME,
        "environment": settings.ENVIRONMENT,
        "services": {
            "erp_database": "connected" if db_manager.erp_db is not None else "disconnected",
            "sc_database": "connected" if db_manager.sc_db is not None else "disconnected",
            "mes_database": "connected" if db_manager.mes_db is not None else "disconnected",
            "ai_database": "connected" if db_manager.ai_db is not None else "disconnected",
            "bedrock_api": "configured" if llm_router.is_bedrock_configured() else "credentials_not_set",
            "bedrock_region": settings.BEDROCK_AWS_REGION,
            "fast_model": settings.BEDROCK_FAST_MODEL,
            "eng_model": settings.BEDROCK_ENG_MODEL,
            "quaoar_url": settings.QUAOAR_URL,
        },
    }


@router.get(
    "/usage",
    summary="Get per-user, per-model, daily trend, and tool-usage analytics",
)
async def get_usage_metrics(
    days: int = Query(default=30, ge=1, le=365, description="Lookback window in days (1-365)."),
    user_email: Optional[str] = Query(default=None, description="Optional email filter."),
    current_user: Dict[str, Any] = Depends(get_current_user),
) -> Dict[str, Any]:
    """Aggregate token usage, success rate, daily trend, top tools, and USD cost."""
    if db_manager.ai_db is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="AI database is not connected.",
        )

    since_iso = (datetime.utcnow() - timedelta(days=days)).isoformat()
    match_filter: Dict[str, Any] = {"created_at": {"$gte": since_iso}}
    if user_email and user_email.strip():
        match_filter["user_email"] = user_email.strip()

    col = db_manager.ai_db["audit_logs"]

    totals_rows = await col.aggregate(
        [
            {"$match": match_filter},
            {
                "$group": {
                    "_id": None,
                    "requests": {"$sum": 1},
                    "success_count": {"$sum": {"$cond": [{"$eq": ["$status", "success"]}, 1, 0]}},
                    "error_count": {"$sum": {"$cond": [{"$eq": ["$status", "error"]}, 1, 0]}},
                    "cancelled_count": {"$sum": {"$cond": [{"$eq": ["$status", "cancelled"]}, 1, 0]}},
                    "input_tokens": {"$sum": {"$ifNull": ["$input_tokens", 0]}},
                    "output_tokens": {"$sum": {"$ifNull": ["$output_tokens", 0]}},
                    "total_tokens": {"$sum": {"$ifNull": ["$total_tokens", 0]}},
                    "tool_calls_count": {"$sum": {"$ifNull": ["$tool_calls_count", 0]}},
                    "estimated_cost_usd": {"$sum": {"$ifNull": ["$estimated_cost_usd", 0.0]}},
                    "avg_latency_ms": {"$avg": {"$ifNull": ["$latency_ms", 0.0]}},
                }
            },
        ]
    ).to_list(length=1)

    t = totals_rows[0] if totals_rows else {}
    total_reqs = int(t.get("requests") or 0)
    success_cnt = int(t.get("success_count") or 0)
    totals = {
        "requests": total_reqs,
        "success_count": success_cnt,
        "error_count": int(t.get("error_count") or 0),
        "cancelled_count": int(t.get("cancelled_count") or 0),
        "success_rate_pct": round((success_cnt / total_reqs) * 100.0, 1) if total_reqs > 0 else 100.0,
        "input_tokens": int(t.get("input_tokens") or 0),
        "output_tokens": int(t.get("output_tokens") or 0),
        "total_tokens": int(t.get("total_tokens") or 0),
        "tool_calls_count": int(t.get("tool_calls_count") or 0),
        "estimated_cost_usd": round(float(t.get("estimated_cost_usd") or 0.0), 6),
        "avg_latency_ms": round(float(t.get("avg_latency_ms") or 0.0), 2),
    }

    by_user_rows = await col.aggregate(
        [
            {"$match": match_filter},
            {
                "$group": {
                    "_id": {"user_id": "$user_id", "user_email": "$user_email"},
                    "requests": {"$sum": 1},
                    "input_tokens": {"$sum": {"$ifNull": ["$input_tokens", 0]}},
                    "output_tokens": {"$sum": {"$ifNull": ["$output_tokens", 0]}},
                    "total_tokens": {"$sum": {"$ifNull": ["$total_tokens", 0]}},
                    "tool_calls_count": {"$sum": {"$ifNull": ["$tool_calls_count", 0]}},
                    "estimated_cost_usd": {"$sum": {"$ifNull": ["$estimated_cost_usd", 0.0]}},
                    "last_active_at": {"$max": "$created_at"},
                }
            },
            {"$sort": {"total_tokens": -1, "requests": -1}},
            {"$limit": 100},
        ]
    ).to_list(length=100)

    by_user = [
        {
            "user_id": r["_id"].get("user_id"),
            "user_email": r["_id"].get("user_email") or "",
            "requests": int(r.get("requests") or 0),
            "input_tokens": int(r.get("input_tokens") or 0),
            "output_tokens": int(r.get("output_tokens") or 0),
            "total_tokens": int(r.get("total_tokens") or 0),
            "tool_calls_count": int(r.get("tool_calls_count") or 0),
            "estimated_cost_usd": round(float(r.get("estimated_cost_usd") or 0.0), 6),
            "last_active_at": r.get("last_active_at"),
        }
        for r in by_user_rows
    ]

    by_model_rows = await col.aggregate(
        [
            {"$match": match_filter},
            {
                "$group": {
                    "_id": "$model",
                    "requests": {"$sum": 1},
                    "input_tokens": {"$sum": {"$ifNull": ["$input_tokens", 0]}},
                    "output_tokens": {"$sum": {"$ifNull": ["$output_tokens", 0]}},
                    "total_tokens": {"$sum": {"$ifNull": ["$total_tokens", 0]}},
                    "estimated_cost_usd": {"$sum": {"$ifNull": ["$estimated_cost_usd", 0.0]}},
                }
            },
            {"$sort": {"total_tokens": -1}},
        ]
    ).to_list(length=50)

    by_model = [
        {
            "model": r.get("_id") or "unknown",
            "requests": int(r.get("requests") or 0),
            "input_tokens": int(r.get("input_tokens") or 0),
            "output_tokens": int(r.get("output_tokens") or 0),
            "total_tokens": int(r.get("total_tokens") or 0),
            "estimated_cost_usd": round(float(r.get("estimated_cost_usd") or 0.0), 6),
        }
        for r in by_model_rows
    ]

    daily_rows = await col.aggregate(
        [
            {"$match": match_filter},
            {
                "$group": {
                    "_id": {"$substrBytes": ["$created_at", 0, 10]},
                    "requests": {"$sum": 1},
                    "total_tokens": {"$sum": {"$ifNull": ["$total_tokens", 0]}},
                    "estimated_cost_usd": {"$sum": {"$ifNull": ["$estimated_cost_usd", 0.0]}},
                }
            },
            {"$sort": {"_id": -1}},
            {"$limit": 30},
        ]
    ).to_list(length=30)

    daily_trend = [
        {
            "date": r.get("_id") or "",
            "requests": int(r.get("requests") or 0),
            "total_tokens": int(r.get("total_tokens") or 0),
            "estimated_cost_usd": round(float(r.get("estimated_cost_usd") or 0.0), 6),
        }
        for r in daily_rows
    ]

    tool_rows = await col.aggregate(
        [
            {"$match": {**match_filter, "tool_names.0": {"$exists": True}}},
            {"$unwind": "$tool_names"},
            {"$group": {"_id": "$tool_names", "calls": {"$sum": 1}}},
            {"$sort": {"calls": -1}},
            {"$limit": 20},
        ]
    ).to_list(length=20)

    top_tools = [
        {"tool": r.get("_id") or "unknown", "calls": int(r.get("calls") or 0)}
        for r in tool_rows
    ]

    return {
        "status": "ok",
        "window_days": days,
        "since": since_iso,
        "requested_by": current_user.get("email") or current_user.get("id"),
        "totals": totals,
        "by_user": by_user,
        "by_model": by_model,
        "daily_trend": daily_trend,
        "top_tools": top_tools,
    }
