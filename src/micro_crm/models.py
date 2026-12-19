"""ORM models. Status/type values are validated in the service layer."""

from datetime import date

from sqlalchemy import Date, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from micro_crm.db import Base

INTERACTION_TYPES = ("email", "call", "meeting", "note")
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
