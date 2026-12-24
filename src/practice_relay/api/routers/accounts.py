from fastapi import APIRouter, HTTPException

from practice_relay.api.deps import SessionDep, SettingsDep, WeightsDep, account_or_404
from practice_relay.api.schemas import (
    ActionIn,
    InteractionIn,
    attention_json,
    signal_json,
    summary_json,
)
from practice_relay.services import actions, records
from practice_relay.services.brief import build_brief

router = APIRouter(prefix="/api/accounts")


@router.get("")
def list_accounts(
    status: str | None = None,
    q: str | None = None,
    sort: str = "silence",
    session=SessionDep,
    settings=SettingsDep,
):
    return [
        summary_json(r) for r in records.list_accounts(session, settings.today, status, q, sort)
    ]


@router.get("/{account_id}")
def get_account(account_id: str, session=SessionDep, settings=SettingsDep):
    detail = account_or_404(session, account_id)
    return {
        **summary_json(records.summarize(detail.account, settings.today)),
        "created_at": detail.account.created_at,
        "contact_list": [
            {"id": c.id, "name": c.name, "role": c.role, "email": c.email} for c in detail.contacts
        ],
        "interactions": [
            {
                "id": i.id,
                "contact_id": i.contact_id,
                "type": i.type,
                "occurred_at": i.occurred_at,
                "notes": i.notes,
            }
            for i in detail.interactions
        ],
    }


@router.get("/{account_id}/brief")
def get_brief(account_id: str, session=SessionDep, settings=SettingsDep, weights=WeightsDep):
    detail = account_or_404(session, account_id)
    b = build_brief(detail.account, settings.today, weights)
    return {
        **attention_json(b.attention),
        "primary_contact": b.primary_contact.name if b.primary_contact else None,
        "last_contact": b.last_contact.id if b.last_contact else None,
        "last_ask": b.last_ask.id if b.last_ask else None,
        "signals": [signal_json(x) for x in detail.account.signals],
    }


@router.post("/{account_id}/actions", status_code=201)
def record_action(account_id: str, body: ActionIn, session=SessionDep, settings=SettingsDep):
    account_or_404(session, account_id)
    try:
        if body.action == "undo":
            actions.undo(session, account_id)
            return {"id": None, "until": None}
        a = actions.record(session, account_id, body.action, settings.today, body.days)
    except records.ValidationError as e:
        raise HTTPException(422, str(e)) from None
    return {"id": a.id, "until": a.until}


@router.post("/{account_id}/interactions", status_code=201)
def log_interaction(account_id: str, body: InteractionIn, session=SessionDep, settings=SettingsDep):
    account_or_404(session, account_id)
    try:
        i = records.log_interaction(session, account_id, today=settings.today, **body.model_dump())
    except records.ValidationError as e:
        raise HTTPException(422, str(e)) from None
    return {"id": i.id}
