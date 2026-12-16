"""Admin metrics & token usage reporting endpoints backed by ai_db['audit_logs']."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status

from api.deps import get_current_user
from core.db import db_manager

router = APIRouter(prefix="/metrics", tags=["AI Usage & Token Metrics"])


@router.get(
    "/usage",
    summary="Get per-user and per-model AI token usage & cost analytics",
)
async def get_usage_metrics(
    days: int = Query(default=30, ge=1, le=365, description="Lookback window in days (1-365)."),
    user_email: Optional[str] = Query(default=None, description="Optional email filter."),
    current_user: Dict[str, Any] = Depends(get_current_user),
) -> Dict[str, Any]:
    """Aggregate token usage, estimated USD cost, and request counts by user and model."""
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
    totals = {
        "requests": int(t.get("requests") or 0),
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

    return {
        "status": "ok",
        "window_days": days,
        "since": since_iso,
        "requested_by": current_user.get("email") or current_user.get("id"),
        "totals": totals,
        "by_user": by_user,
        "by_model": by_model,
    }
