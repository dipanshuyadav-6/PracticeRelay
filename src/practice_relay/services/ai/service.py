"""PRD 3: AI features. Each one validates model output and falls back to rules on any failure."""

import hashlib
import json
import logging
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import date, datetime

from sqlalchemy.orm import Session

from practice_relay.config import AttentionWeights
from practice_relay.data.models import (
    INTERACTION_TYPES,
    SIGNAL_KINDS,
    TAGS,
    Account,
    Contact,
    ExtractionRun,
    Insight,
    Signal,
)
from practice_relay.services import records, signals
from practice_relay.services.ai import fallback, prompts
from practice_relay.services.ai.guardrails import fabrication_problems, valid_ids
from practice_relay.services.ai.provider import LLMError, LLMProvider, call
from practice_relay.services.ai.schemas import (
    AnswerOut,
    BriefOut,
    CitedText,
    DraftOut,
    ExtractionOut,
    Fact,
    Match,
    ParsedNoteOut,
)
from practice_relay.services.attention import assess_account
from practice_relay.services.brief import build_brief

log = logging.getLogger("practice_relay.ai")
UNAVAILABLE = "Rules mode: AI unavailable, showing the rule-based version."


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def fingerprint(*parts) -> str:
    return hashlib.sha256(json.dumps(parts, default=str, sort_keys=True).encode()).hexdigest()


def _notes_key(account: Account) -> list:
    return sorted((i.id, i.occurred_at, i.type, i.notes) for i in account.interactions)


def _signals_key(account: Account) -> list:
    return sorted((s.id, s.status, s.description, s.due_date) for s in account.signals)


def _parse_date(value: str | None) -> date | None:
    try:
        return date.fromisoformat(value) if value else None
    except ValueError:
        return None


def _signals_text(account: Account) -> str:
    rows = [
        f"- {s.id}: {s.kind}{'/' + s.side if s.side else ''}{'/' + s.tag if s.tag else ''} "
        f"{s.description} (date {s.due_date})"
        for s in account.signals
        if s.active
    ]
    return "\n".join(rows) or "(none)"


# ---------------------------------------------------------------- signal extraction


@dataclass
class ExtractionResult:
    mode: str
    added: int = 0
    dropped: int = 0
    cached: bool = False
    note: str | None = None


def _same(a_kind, a_label, a_sources, s: Signal) -> bool:
    return (
        a_kind == s.kind
        and a_label == (s.tag or s.side)
        and bool(set(a_sources) & set(s.source_ids))
    )


def _extraction_fp(account: Account, provider: LLMProvider, today: date) -> str:
    return fingerprint(
        "extract", prompts.PROMPT_VERSION, provider.model, today, _notes_key(account)
    )


def _extract_call(provider: LLMProvider, account: Account, today: date) -> ExtractionOut:
    user = prompts.EXTRACT.format(history=prompts.render_history(account, today))
    return call(
        provider, "extract", account.id, system=prompts.SYSTEM, user=user, schema=ExtractionOut
    ).output


def _apply_extraction(
    session: Session, account: Account, out: ExtractionOut, fp: str, today: date
) -> ExtractionResult:
    allowed = {i.id for i in account.interactions}
    result = ExtractionResult(mode="ai")
    # Owner decisions win: keep accepted/rejected/done/owner signals, replace proposals.
    kept = [s for s in account.signals if s.status != "proposed" or s.origin == "owner"]
    for s in account.signals:
        if s not in kept:
            session.delete(s)
    session.flush()
    for x in out.signals:
        ids = valid_ids(x.source_ids, allowed)
        label = x.tag if x.kind == "tag" else x.side if x.kind == "open_item" else None
        bad = (
            not ids
            or x.kind not in SIGNAL_KINDS
            or (x.kind == "tag" and x.tag not in TAGS)
            or (x.kind == "open_item" and x.side not in ("us", "them"))
            or (x.kind in ("hold", "deadline") and _parse_date(x.date) is None)
        )
        if bad or any(_same(x.kind, label, ids, s) for s in kept):
            result.dropped += int(bad)
            continue
        session.add(
            Signal(
                id=signals.next_id(session, Signal.id, "sig"),
                account_id=account.id,
                kind=x.kind,
                side=x.side if x.kind == "open_item" else None,
                tag=x.tag if x.kind == "tag" else None,
                description=x.description,
                due_date=_parse_date(x.date),
                source_ids=ids,
                origin="ai",
                status="proposed",
                created_on=today,
            )
        )
        session.flush()
        result.added += 1
    run = session.get(ExtractionRun, account.id) or ExtractionRun(account_id=account.id)
    run.fingerprint, run.ran_at = fp, _now()
    session.merge(run)
    session.commit()
    session.refresh(account)
    return result


def refresh_signals(
    session: Session,
    account: Account,
    provider: LLMProvider | None,
    today: date,
    force: bool = False,
) -> ExtractionResult:
    if provider is None:
        return ExtractionResult(
            mode="rules", note="AI off: signals come from seed data and your own entries."
        )
    fp = _extraction_fp(account, provider, today)
    run = session.get(ExtractionRun, account.id)
    if run and run.fingerprint == fp and not force:
        return ExtractionResult(mode="ai", cached=True)
    try:
        out = _extract_call(provider, account, today)
    except LLMError:
        return ExtractionResult(mode="rules", note=UNAVAILABLE)
    return _apply_extraction(session, account, out, fp, today)


def refresh_all(
    session: Session, provider: LLMProvider, today: date, workers: int = 4
) -> dict[str, ExtractionResult]:
    """Re-read every account's notes. Provider calls run in parallel; writes are sequential."""
    accounts = records.load_accounts(session)
    todo = {}
    results: dict[str, ExtractionResult] = {}
    for a in accounts:
        fp = _extraction_fp(a, provider, today)
        run = session.get(ExtractionRun, a.id)
        if run and run.fingerprint == fp:
            results[a.id] = ExtractionResult(mode="ai", cached=True)
        else:
            todo[a.id] = (a, fp)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = {
            aid: pool.submit(_extract_call, provider, a, today) for aid, (a, _) in todo.items()
        }
    for aid, fut in futures.items():
        a, fp = todo[aid]
        try:
            results[aid] = _apply_extraction(session, a, fut.result(), fp, today)
        except LLMError:
            results[aid] = ExtractionResult(mode="rules", note=UNAVAILABLE)
    return results


# ---------------------------------------------------------------- brief + rationale


@dataclass
class InsightView:
    mode: str
    narrative: list[CitedText]
    facts: list[Fact]
    rationale: CitedText
    generated_at: str
    note: str | None = None
    dropped: int = 0


def _rules_view(
    account: Account, today: date, w: AttentionWeights, note: str | None = None
) -> InsightView:
    narrative, facts, rationale = fallback.rules_insight(account, build_brief(account, today, w))
    return InsightView("rules", narrative, facts, rationale, _now(), note)


def get_insight(
    session: Session,
    account: Account,
    provider: LLMProvider | None,
    today: date,
    w: AttentionWeights,
    force: bool = False,
) -> InsightView:
    if provider is None:
        return _rules_view(account, today, w)
    attention = assess_account(account, today, w)
    fp = fingerprint(
        "brief",
        prompts.PROMPT_VERSION,
        provider.model,
        today,
        _notes_key(account),
        _signals_key(account),
        attention.next_action.text,
    )
    cached = session.get(Insight, account.id)
    if cached and cached.fingerprint == fp and not force:
        return InsightView(
            **{
                **cached.payload,
                "narrative": [CitedText(**x) for x in cached.payload["narrative"]],
                "facts": [Fact(**x) for x in cached.payload["facts"]],
                "rationale": CitedText(**cached.payload["rationale"]),
            }
        )
    user = prompts.BRIEF.format(
        next_action=attention.next_action.text,
        reasons="; ".join(r.text for r in attention.reasons) or "none",
        signals=_signals_text(account),
        history=prompts.render_history(account, today),
    )
    try:
        out = call(
            provider, "brief", account.id, system=prompts.SYSTEM, user=user, schema=BriefOut
        ).output
    except LLMError:
        return _rules_view(account, today, w, note=UNAVAILABLE)

    allowed = {i.id for i in account.interactions}
    dropped = 0
    narrative, facts = [], []
    for s in out.narrative:  # BR3.1: uncited statements are removed
        ids = valid_ids(s.source_ids, allowed)
        if ids:
            narrative.append(CitedText(text=s.text, source_ids=ids))
        else:
            dropped += 1
    for f in out.key_facts:
        ids = valid_ids(f.source_ids, allowed)
        if ids:
            facts.append(Fact(label=f.label, text=f.text, source_ids=ids))
        else:
            dropped += 1
    rationale_ids = valid_ids(out.rationale.source_ids, allowed)
    # BR3.2: constraints beat suggestions. On hold / nothing to do -> rules text only.
    if attention.hold or attention.next_action.kind in ("hold", "none") or not rationale_ids:
        rationale = fallback.rules_rationale(attention)
    else:
        rationale = CitedText(text=out.rationale.text, source_ids=rationale_ids)
    if not narrative:
        return _rules_view(account, today, w, note=UNAVAILABLE)

    view = InsightView("ai", narrative, facts, rationale, _now(), None, dropped)
    payload = {
        **view.__dict__,
        "narrative": [x.model_dump() for x in narrative],
        "facts": [x.model_dump() for x in facts],
        "rationale": rationale.model_dump(),
    }
    row = session.get(Insight, account.id) or Insight(account_id=account.id)
    row.fingerprint, row.mode, row.payload, row.generated_at = fp, "ai", payload, view.generated_at
    session.merge(row)
    session.commit()
    return view


# ---------------------------------------------------------------- drafts


@dataclass
class DraftView:
    mode: str
    contact: Contact | None
    subject: str | None
    body: str | None
    source_ids: list[str] = field(default_factory=list)
    problems: list[str] = field(default_factory=list)
    note: str | None = None


def draft_followup(
    session: Session,
    account: Account,
    provider: LLMProvider | None,
    today: date,
    w: AttentionWeights,
) -> DraftView:
    a = assess_account(account, today, w)
    n = a.next_action
    if n.kind in ("hold", "none"):  # BR3.2: no outreach for holds
        return DraftView("rules", None, None, None, note=f"No outreach suggested. {n.text}")
    contact = n.contact
    template = fallback.rules_draft(account, a)
    rules = DraftView("rules", contact, template[0], template[1], n.source_ids)
    if provider is None:
        return rules
    user = prompts.DRAFT.format(
        contact=contact.name,
        role=contact.role,
        next_action=n.text,
        history=prompts.render_history(account, today),
    )
    try:
        out = call(
            provider, "draft", account.id, system=prompts.SYSTEM, user=user, schema=DraftOut
        ).output
    except LLMError:
        rules.note = UNAVAILABLE
        return rules
    history = " ".join(i.notes for i in account.interactions)
    problems = fabrication_problems(f"{out.subject}\n{out.body}", history)
    if problems:  # BR3.4: never show a draft that invents facts
        rules.problems, rules.note = (
            problems,
            "The AI draft failed a safety check, so this is the template draft.",
        )
        log.warning("draft_guardrail account=%s problems=%d", account.id, len(problems))
        return rules
    ids = valid_ids(out.source_ids, {i.id for i in account.interactions})
    return DraftView("ai", contact, out.subject, out.body, ids)


# ---------------------------------------------------------------- free-text logging


@dataclass
class ParsedNote:
    mode: str
    contact_id: str
    type: str
    occurred_at: date
    notes: str
    new_signals: list[dict]
    close_signal_ids: list[str]
    note: str | None = None


def parse_note(
    session: Session, account: Account, provider: LLMProvider | None, text: str, today: date
) -> ParsedNote:
    rules = fallback.rules_parse_note(account, text, today)
    if provider is None:
        return ParsedNote("rules", **rules)
    user = prompts.PARSE_NOTE.format(
        note=text, signals=_signals_text(account), history=prompts.render_history(account, today)
    )
    try:
        out = call(
            provider,
            "parse_note",
            account.id,
            system=prompts.SYSTEM,
            user=user,
            schema=ParsedNoteOut,
        ).output
    except LLMError:
        return ParsedNote("rules", **rules, note=UNAVAILABLE)
    contact_ids = {c.id for c in account.contacts}
    open_ids = {s.id for s in account.signals if s.active}
    when = _parse_date(out.occurred_at) or today
    new = [
        {
            "kind": s.kind,
            "side": s.side,
            "tag": s.tag,
            "description": s.description,
            "date": _parse_date(s.date),
        }
        for s in out.new_signals
        if s.kind in SIGNAL_KINDS
    ]
    return ParsedNote(
        mode="ai",
        contact_id=out.contact_id if out.contact_id in contact_ids else rules["contact_id"],
        type=out.type if out.type in INTERACTION_TYPES else rules["type"],
        occurred_at=min(when, today),
        notes=out.notes.strip() or text,
        new_signals=new,
        close_signal_ids=[i for i in out.close_signal_ids if i in open_ids],
    )


def confirm_note(session: Session, account_id: str, p: ParsedNote, today: date):
    """Owner confirmed the parsed note: save it, close resolved items, add new ones (BR3.3)."""
    interaction = records.log_interaction(
        session,
        account_id,
        contact_id=p.contact_id,
        type=p.type,
        occurred_at=p.occurred_at,
        notes=p.notes,
        today=today,
    )
    for sid in p.close_signal_ids:
        s = session.get(Signal, sid)
        if s and s.account_id == account_id:
            s.status = "done"
    session.commit()
    origin = "ai" if p.mode == "ai" else "rules"
    for s in p.new_signals:
        signals.add_signal(
            session,
            account_id,
            kind=s["kind"],
            side=s.get("side"),
            tag=s.get("tag"),
            description=s["description"],
            due_date=s.get("date"),
            source_ids=[interaction.id],
            raised_on=p.occurred_at,
            origin=origin,
        )
    return interaction


# ---------------------------------------------------------------- ask your accounts


@dataclass
class AnswerView:
    mode: str
    answer_found: bool
    answer: str
    matches: list[tuple[Account, Match]]
    note: str | None = None


def _rules_answer(accounts: list[Account], question: str, note: str | None = None) -> AnswerView:
    hits = fallback.rules_ask(accounts, question)
    matches = [
        (
            a,
            Match(
                account_id=a.id,
                explanation=" ".join(i.notes for i in a.interactions if i.id in ids),
                source_ids=ids,
            ),
        )
        for a, ids in hits
    ]
    answer = (
        f"{len(matches)} account(s) mention this in their notes."
        if matches
        else "Nothing in the notes answers that."
    )
    return AnswerView("rules", bool(matches), answer, matches, note)


def ask(session: Session, provider: LLMProvider | None, question: str, today: date) -> AnswerView:
    accounts = sorted(records.load_accounts(session), key=lambda a: a.id)
    if provider is None:
        return _rules_answer(accounts, question)
    histories = "\n\n".join(f"[{a.id}]\n{prompts.render_history(a, today)}" for a in accounts)
    try:
        out = call(
            provider,
            "ask",
            None,
            system=prompts.SYSTEM,
            schema=AnswerOut,
            user=prompts.ASK.format(question=question, histories=histories),
        ).output
    except LLMError:
        return _rules_answer(accounts, question, UNAVAILABLE)
    by_id = {a.id: a for a in accounts}
    matches = []
    for m in out.matches:
        a = by_id.get(m.account_id)
        ids = valid_ids(m.source_ids, {i.id for i in a.interactions}) if a else []
        if a and ids:
            matches.append((a, Match(account_id=a.id, explanation=m.explanation, source_ids=ids)))
    found = out.answer_found and bool(matches)
    return AnswerView(
        "ai", found, out.answer if found else "Nothing in the notes answers that.", matches
    )
