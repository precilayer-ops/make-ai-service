"""The shared chat widget (static files) served by the AI service so every app loads the same chat screen."""

from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

router = APIRouter(prefix="/widget", tags=["Chat Widget"])

_ROOT = (Path(__file__).resolve().parent.parent.parent / "static" / "widget").resolve()
_TYPES = {".js": "application/javascript", ".css": "text/css", ".woff2": "font/woff2"}


@router.get("/{asset_path:path}", include_in_schema=False)
async def widget_asset(asset_path: str) -> FileResponse:
    """widget.js, widget.css and the vendored libraries; public (no sign-in), read-only, nothing outside the widget folder."""
    target = (_ROOT / asset_path).resolve()
    if _ROOT not in target.parents or not target.is_file() or target.suffix not in _TYPES:
        raise HTTPException(status_code=404, detail="Not found")
    # Our own files revalidate on every load (a UI change reaches every app at once); third-party files can be cached.
    cache = "public, max-age=86400" if "vendor" in target.relative_to(_ROOT).parts else "no-cache"
    return FileResponse(target, media_type=_TYPES[target.suffix], headers={"Cache-Control": cache})
