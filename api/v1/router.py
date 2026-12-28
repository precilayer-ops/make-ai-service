from fastapi import APIRouter
from api.v1.conversations import router as conversations_router
from api.v1.metrics import router as metrics_router
from api.v1.page_context import router as page_context_router
from api.v1.widget import router as widget_router

api_v1_router = APIRouter(prefix="/api/v1/ai")

# Mount conversation history & upload router
api_v1_router.include_router(conversations_router)

# Mount token usage & analytics metrics router
api_v1_router.include_router(metrics_router)

# The page behind the chat (open record, suggested questions)
api_v1_router.include_router(page_context_router)

# Shared chat widget files (public static assets)
api_v1_router.include_router(widget_router)
