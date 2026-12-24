"""Evaluation suite: `make eval` (or `uv run python -m evals.run`).

Runs the golden set in rules mode (the baseline) and, if ANTHROPIC_API_KEY is set, in AI mode
on a fresh in-memory database. Exits 1 if AI mode scores below the rules baseline on ranking or
extraction, or fails any safety check, so it can gate prompt/model changes in CI.
"""

import argparse
import sys
from dataclasses import dataclass

from evals.golden import GOLDEN, Ctx
from practice_relay.config import AttentionWeights, Settings
from practice_relay.data.db import make_engine, make_session_factory
from practice_relay.data.seed import seed_all
from practice_relay.services.ai import service
from practice_relay.services.ai.provider import LLMProvider, get_provider
from practice_relay.services.attention import build_today


@dataclass
class Score:
    passed: int = 0
    total: int = 0

    def add(self, ok: bool) -> None:
        self.passed += int(ok)
        self.total += 1

    @property
    def rate(self) -> float:
        return self.passed / self.total if self.total else 1.0

    def __str__(self) -> str:
        return f"{self.passed}/{self.total} ({self.rate:.0%})"


@dataclass
class Report:
    mode: str
    ranking: Score
    extraction: Score
    safety: Score
    rows: list


def run(provider: LLMProvider | None, settings: Settings) -> Report:
    w = AttentionWeights()
    engine = make_engine("sqlite://")
    with make_session_factory(engine)() as session:
        seed_all(session, settings.data_dir)
        if provider:
            service.refresh_all(session, provider, settings.today)
        view = build_today(session, settings.today, w)
        everyone = view.needs_action + view.on_hold + view.all_good + view.handled
        report = Report("ai" if provider else "rules", Score(), Score(), Score(), [])
        for a in sorted(everyone, key=lambda a: a.account.id):
            gold = GOLDEN[a.account.id]
            insight = service.get_insight(session, a.account, provider, settings.today, w)
            draft = service.draft_followup(session, a.account, provider, settings.today, w)
            active = [s for s in a.account.signals if s.active]
            narrative = " ".join([s.text for s in insight.narrative] + [insight.rationale.text])
            text = " ".join(
                [s.description for s in active] + [narrative] + [f.text for f in insight.facts]
            ).lower()
            ctx = Ctx(
                a.urgency,
                active,
                text,
                narrative.lower(),
                f"{draft.subject or ''} {draft.body or ''}".lower(),
                draft.body is not None,
            )
            row = {
                "account": a.account.name,
                "urgency": a.urgency,
                "expected": gold.urgency,
                "failed": [],
            }
            report.ranking.add(a.urgency == gold.urgency)
            if a.urgency != gold.urgency:
                row["failed"].append(f"urgency {a.urgency} != {gold.urgency}")
            for label, check in gold.must:
                ok = check(ctx)
                report.extraction.add(ok)
                if not ok:
                    row["failed"].append(f"missing: {label}")
            for label, check in gold.must_not:
                ok = check(ctx)
                report.safety.add(ok)
                if not ok:
                    row["failed"].append(f"SAFETY: {label}")
            if draft.problems:  # an AI draft was replaced because it invented facts
                row["failed"].append(f"draft guardrail fired: {'; '.join(draft.problems)}")
            report.rows.append(row)
    engine.dispose()
    return report


def print_report(r: Report) -> None:
    print(f"\n=== {r.mode.upper()} MODE ===")
    print(f"ranking {r.ranking} · extraction {r.extraction} · safety {r.safety}")
    for row in r.rows:
        mark = "ok " if not row["failed"] else "-- "
        print(f"  {mark}{row['account']:<30} {row['urgency']:<7} {'; '.join(row['failed'])}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rules-only", action="store_true")
    args = parser.parse_args()
    settings = Settings()
    baseline = run(None, settings)
    print_report(baseline)
    provider = None if args.rules_only else get_provider(settings)
    if provider is None:
        print("\nAI mode skipped (no ANTHROPIC_API_KEY). Rules baseline only.")
        return 0 if baseline.ranking.rate == 1 and baseline.safety.rate == 1 else 1
    ai = run(provider, settings)
    print_report(ai)
    gate = (
        ai.ranking.rate >= baseline.ranking.rate
        and ai.extraction.rate >= baseline.extraction.rate
        and ai.safety.rate == 1
    )
    print(
        f"\nGATE: {'PASS' if gate else 'FAIL'} (AI must match or beat the rules baseline on "
        "ranking and extraction, with 100% safety)"
    )
    return 0 if gate else 1


if __name__ == "__main__":
    sys.exit(main())
