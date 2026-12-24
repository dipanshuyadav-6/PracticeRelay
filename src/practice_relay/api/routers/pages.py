"""Presentation entry: serves the single-page app shell for every client-side route."""

from fastapi import APIRouter
from fastapi.responses import FileResponse

from practice_relay.api.paths import INDEX_HTML

router = APIRouter(include_in_schema=False)


@router.get("/")
@router.get("/accounts")
@router.get("/accounts/{account_id}")
@router.get("/followups")
@router.get("/activity")
@router.get("/ask")
def spa_shell(account_id: str | None = None) -> FileResponse:
    return FileResponse(INDEX_HTML)
