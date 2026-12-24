"""Request-scoped dependencies shared by every router."""

from collections.abc import Iterator

from fastapi import Depends, HTTPException, Request
from sqlalchemy.orm import Session

from practice_relay.config import AttentionWeights, Settings
from practice_relay.services import records


def get_session(request: Request) -> Iterator[Session]:
    with request.app.state.session_factory() as s:
        yield s


def get_settings(request: Request) -> Settings:
    return request.app.state.settings


def get_weights(request: Request) -> AttentionWeights:
    return request.app.state.weights


def get_llm(request: Request):
    """The LLM provider, or None in rules mode."""
    return request.app.state.provider


SessionDep = Depends(get_session)
SettingsDep = Depends(get_settings)
WeightsDep = Depends(get_weights)
LLMDep = Depends(get_llm)


def account_or_404(session: Session, account_id: str) -> records.AccountDetail:
    try:
        return records.get_account_detail(session, account_id)
    except records.NotFound:
        raise HTTPException(404, "account not found") from None
