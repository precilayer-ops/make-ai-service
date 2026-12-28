"""What the chat shows about the page behind it: the open record's number and questions that fit it."""

import asyncio
from typing import Any, Dict

from fastapi import APIRouter, Depends

from api.deps import get_current_user
from core.page_context import open_page

router = APIRouter(tags=["Chat Widget"])


@router.get("/page-context", summary="The record or page the person has open, by its address in the app")
async def page_context(path: str, current_user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    page = await asyncio.to_thread(open_page, path)
    return {"label": page.label, "prompts": [{"label": p, "prompt": p} for p in page.prompts]}
