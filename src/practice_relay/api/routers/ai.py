"""AI endpoints: cited brief, drafts, ask, quick notes, signal re-reads."""

from fastapi import APIRouter, HTTPException

from practice_relay.api.deps import LLMDep, SessionDep, SettingsDep, WeightsDep, account_or_404
from practice_relay.api.schemas import NoteConfirmIn, NoteIn
from practice_relay.services import records
from practice_relay.services.ai import service

router = APIRouter(prefix="/api")


@router.get("/accounts/{account_id}/insight")
def insight(
    account_id: str,
    refresh: bool = False,
    session=SessionDep,
    settings=SettingsDep,
    weights=WeightsDep,
    llm=LLMDep,
):
    detail = account_or_404(session, account_id)
    v = service.get_insight(session, detail.account, llm, settings.today, weights, force=refresh)
    return {
        "mode": v.mode,
        "note": v.note,
        "generated_at": v.generated_at,
        "dropped": v.dropped,
        "narrative": [x.model_dump() for x in v.narrative],
        "key_facts": [x.model_dump() for x in v.facts],
        "rationale": v.rationale.model_dump(),
    }


@router.post("/accounts/{account_id}/draft")
def draft(
    account_id: str, session=SessionDep, settings=SettingsDep, weights=WeightsDep, llm=LLMDep
):
    detail = account_or_404(session, account_id)
    v = service.draft_followup(session, detail.account, llm, settings.today, weights)
    return {
        "mode": v.mode,
        "to": v.contact.email if v.contact else None,
        "subject": v.subject,
        "body": v.body,
        "source_ids": v.source_ids,
        "problems": v.problems,
        "note": v.note,
    }


@router.get("/ask")
def ask(q: str, session=SessionDep, settings=SettingsDep, llm=LLMDep):
    a = service.ask(session, llm, q, settings.today)
    return {
        "mode": a.mode,
        "answer_found": a.answer_found,
        "answer": a.answer,
        "matches": [
            {"account_id": acc.id, "name": acc.name, **m.model_dump()} for acc, m in a.matches
        ],
    }


@router.post("/accounts/{account_id}/signals/refresh")
def refresh_signals(account_id: str, session=SessionDep, settings=SettingsDep, llm=LLMDep):
    detail = account_or_404(session, account_id)
    r = service.refresh_signals(session, detail.account, llm, settings.today, force=True)
    return {"added": r.added, "note": r.note}


@router.post("/signals/refresh-all")
def refresh_all(session=SessionDep, settings=SettingsDep, llm=LLMDep):
    if llm is not None:
        service.refresh_all(session, llm, settings.today)
    return {"ok": llm is not None}


@router.post("/accounts/{account_id}/notes/parse")
def parse_note(account_id: str, body: NoteIn, session=SessionDep, settings=SettingsDep, llm=LLMDep):
    detail = account_or_404(session, account_id)
    p = service.parse_note(session, detail.account, llm, body.note, settings.today)
    return {
        "mode": p.mode,
        "contact_id": p.contact_id,
        "type": p.type,
        "occurred_at": p.occurred_at,
        "notes": p.notes,
        "new_signals": p.new_signals,
        "close_signal_ids": p.close_signal_ids,
        "note": p.note,
    }


@router.post("/accounts/{account_id}/notes/confirm", status_code=201)
def confirm_note(account_id: str, body: NoteConfirmIn, session=SessionDep, settings=SettingsDep):
    account_or_404(session, account_id)
    parsed = service.ParsedNote(
        body.mode,
        body.contact_id,
        body.type,
        body.occurred_at,
        body.notes,
        [s.model_dump() for s in body.new_signals if s.description.strip()],
        body.close_signal_ids,
    )
    try:
        service.confirm_note(session, account_id, parsed, settings.today)
    except records.ValidationError as e:
        raise HTTPException(422, str(e)) from None
    return {"ok": True}
