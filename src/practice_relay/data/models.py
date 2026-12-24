"""ORM models. Status/type values are validated in the service layer."""

from datetime import date

from sqlalchemy import JSON, Date, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from practice_relay.data.db import Base

INTERACTION_TYPES = ("email", "call", "meeting", "note")
SIGNAL_KINDS = ("open_item", "hold", "deadline", "tag")
TAGS = ("expansion", "product_request", "risk", "resolved")
ACTIVE_STATUSES = ("proposed", "accepted")
ACCOUNT_STATUSES = ("prospect", "customer")


class Account(Base):
    __tablename__ = "accounts"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    status: Mapped[str] = mapped_column(String(16), index=True)
    created_at: Mapped[date] = mapped_column(Date)

    contacts: Mapped[list["Contact"]] = relationship(
        back_populates="account", order_by="Contact.id"
    )
    interactions: Mapped[list["Interaction"]] = relationship(back_populates="account")
    signals: Mapped[list["Signal"]] = relationship(order_by="Signal.id")
    actions: Mapped[list["Action"]] = relationship(order_by="Action.id")


class Contact(Base):
    __tablename__ = "contacts"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    account_id: Mapped[str] = mapped_column(ForeignKey("accounts.id"), index=True)
    name: Mapped[str] = mapped_column(String(200))
    email: Mapped[str] = mapped_column(String(320), unique=True)
    role: Mapped[str] = mapped_column(String(100))

    account: Mapped[Account] = relationship(back_populates="contacts")

    @property
    def first_name(self) -> str:
        return self.name.split()[0]


class Interaction(Base):
    __tablename__ = "interactions"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    account_id: Mapped[str] = mapped_column(ForeignKey("accounts.id"), index=True)
    contact_id: Mapped[str] = mapped_column(ForeignKey("contacts.id"))
    type: Mapped[str] = mapped_column(String(16))
    occurred_at: Mapped[date] = mapped_column(Date, index=True)
    notes: Mapped[str] = mapped_column(Text)

    account: Mapped[Account] = relationship(back_populates="interactions")
    contact: Mapped[Contact] = relationship()

    @property
    def is_contact(self) -> bool:
        """Internal notes are shown but never count as contact with the account (BR1.2)."""
        return self.type != "note"


class Signal(Base):
    """An open item, hold, deadline or tag. Each cites the interactions it came from.

    origin: seed | owner | ai | rules.  status: proposed | accepted | rejected | done.
    due_date means: due date (open_item), hold-until (hold), event date (deadline).
    """

    __tablename__ = "signals"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    account_id: Mapped[str] = mapped_column(ForeignKey("accounts.id"), index=True)
    kind: Mapped[str] = mapped_column(String(16))
    side: Mapped[str | None] = mapped_column(String(8))
    tag: Mapped[str | None] = mapped_column(String(32))
    description: Mapped[str] = mapped_column(Text)
    due_date: Mapped[date | None] = mapped_column(Date)
    source_ids: Mapped[list[str]] = mapped_column(JSON, default=list)
    origin: Mapped[str] = mapped_column(String(8), default="owner")
    status: Mapped[str] = mapped_column(String(10), default="proposed")
    created_on: Mapped[date | None] = mapped_column(Date)

    @property
    def active(self) -> bool:
        return self.status in ACTIVE_STATUSES


class Action(Base):
    """Owner's done / snooze / dismiss on a Today item."""

    __tablename__ = "actions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    account_id: Mapped[str] = mapped_column(ForeignKey("accounts.id"), index=True)
    action: Mapped[str] = mapped_column(String(8))
    acted_on: Mapped[date] = mapped_column(Date)
    until: Mapped[date | None] = mapped_column(Date)
    # Done/dismiss hide the item until an interaction newer than this one is logged.
    last_interaction_id: Mapped[str | None] = mapped_column(String(32))


class Insight(Base):
    """Cached AI (or rules) brief for an account, valid while `fingerprint` matches."""

    __tablename__ = "insights"

    account_id: Mapped[str] = mapped_column(ForeignKey("accounts.id"), primary_key=True)
    fingerprint: Mapped[str] = mapped_column(String(64))
    mode: Mapped[str] = mapped_column(String(8))
    payload: Mapped[dict] = mapped_column(JSON)
    generated_at: Mapped[str] = mapped_column(String(32))


class ExtractionRun(Base):
    """Last AI signal extraction per account; skipped while the notes are unchanged."""

    __tablename__ = "extraction_runs"

    account_id: Mapped[str] = mapped_column(ForeignKey("accounts.id"), primary_key=True)
    fingerprint: Mapped[str] = mapped_column(String(64))
    ran_at: Mapped[str] = mapped_column(String(32))
