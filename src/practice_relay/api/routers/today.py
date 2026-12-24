from fastapi import APIRouter, HTTPException, Request

from practice_relay.api.deps import SessionDep, SettingsDep, WeightsDep
from practice_relay.api.schemas import attention_json
from practice_relay.services import records
from practice_relay.services.attention import build_today

router = APIRouter(prefix="/api")


@router.get("/today")
def today(session=SessionDep, settings=SettingsDep, weights=WeightsDep):
    v = build_today(session, settings.today, weights)
    return {
        "today": settings.today,
        **{
            k: [attention_json(a) for a in getattr(v, k)]
            for k in ("needs_action", "on_hold", "all_good", "handled")
        },
    }


@router.get("/status")
def status(request: Request, settings=SettingsDep):
    """Runtime mode, so the UI can say whether AI is on."""
    return {
        "today": settings.today,
        "ai_on": request.app.state.provider is not None,
        "ai_model": settings.ai_model,
        "extraction": request.app.state.extraction,
    }


@router.get("/interactions/timeline")
def interactions_timeline(range: str = "7", session=SessionDep, settings=SettingsDep):
    """Interaction counts per day (7, 30 days) or per month (all) for the Overview chart."""
    try:
        return records.interaction_timeline(session, settings.today, range)
    except records.ValidationError as e:
        raise HTTPException(422, str(e)) from None
