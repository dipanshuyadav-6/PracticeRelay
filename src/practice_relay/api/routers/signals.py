from fastapi import APIRouter, HTTPException

from practice_relay.api.deps import SessionDep, SettingsDep, account_or_404
from practice_relay.api.schemas import SignalIn, signal_json
from practice_relay.services import records, signals

router = APIRouter(prefix="/api")


@router.get("/followups")
def list_followups(session=SessionDep):
    """Open items the owner owes, across accounts (not rejected): the to-do list."""
    out = []
    for acc in records.load_accounts(session):
        for s in acc.signals:
            if s.kind == "open_item" and s.side == "us" and s.status != "rejected":
                out.append({**signal_json(s), "account_id": acc.id, "account_name": acc.name})
    return out


@router.post("/accounts/{account_id}/signals", status_code=201)
def add_signal(account_id: str, body: SignalIn, session=SessionDep, settings=SettingsDep):
    detail = account_or_404(session, account_id)
    fields = body.model_dump()
    if not fields["source_ids"] and detail.interactions:
        fields["source_ids"] = [detail.interactions[0].id]  # default: cite the latest interaction
    try:
        s = signals.add_signal(session, account_id, raised_on=settings.today, **fields)
    except records.ValidationError as e:
        raise HTTPException(422, str(e)) from None
    return signal_json(s)


@router.post("/signals/{signal_id}/status")
def set_signal_status(signal_id: str, status: str, session=SessionDep):
    try:
        return signal_json(signals.set_status(session, signal_id, status))
    except records.ValidationError as e:
        raise HTTPException(404, str(e)) from None
