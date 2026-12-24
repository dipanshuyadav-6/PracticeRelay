"""Idempotent loader for the sample CSVs. Logs ids and counts only, never note text or emails."""

import csv
import logging
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

from sqlalchemy.orm import Session

from practice_relay.data.models import (
    ACCOUNT_STATUSES,
    INTERACTION_TYPES,
    Account,
    Contact,
    Interaction,
)

log = logging.getLogger(__name__)


@dataclass
class SeedReport:
    inserted: int = 0
    rejected: list[str] = field(default_factory=list)


def _rows(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def seed_all(session: Session, data_dir: Path) -> SeedReport:
    report = SeedReport()

    for r in _rows(data_dir / "customers.csv"):
        if r["status"] not in ACCOUNT_STATUSES:
            report.rejected.append(r["id"])
        elif session.get(Account, r["id"]) is None:
            session.add(
                Account(
                    id=r["id"],
                    name=r["name"],
                    status=r["status"],
                    created_at=date.fromisoformat(r["created_at"]),
                )
            )
            report.inserted += 1
    session.flush()

    for r in _rows(data_dir / "contacts.csv"):
        if session.get(Account, r["customer_id"]) is None:
            report.rejected.append(r["id"])
        elif session.get(Contact, r["id"]) is None:
            session.add(
                Contact(
                    id=r["id"],
                    account_id=r["customer_id"],
                    name=r["name"],
                    email=r["email"],
                    role=r["role"],
                )
            )
            report.inserted += 1
    session.flush()

    for r in _rows(data_dir / "interactions.csv"):
        contact = session.get(Contact, r["contact_id"])
        valid = (
            session.get(Account, r["customer_id"]) is not None
            and contact is not None
            and contact.account_id == r["customer_id"]
            and r["type"] in INTERACTION_TYPES
        )
        if not valid:
            report.rejected.append(r["id"])
        elif session.get(Interaction, r["id"]) is None:
            session.add(
                Interaction(
                    id=r["id"],
                    account_id=r["customer_id"],
                    contact_id=r["contact_id"],
                    type=r["type"],
                    occurred_at=date.fromisoformat(r["occurred_at"]),
                    notes=r["notes"],
                )
            )
            report.inserted += 1

    session.commit()
    from practice_relay.services.signals import seed_signals

    report.inserted += seed_signals(session, data_dir / "seed_signals.json")
    if report.rejected:
        log.warning("seed rejected %d rows: %s", len(report.rejected), ",".join(report.rejected))
    log.info("seed inserted %d rows", report.inserted)
    return report
