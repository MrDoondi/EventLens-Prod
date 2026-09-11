from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.account.models import Account
from app.organization.models import Organization


class OrganizationRepository:
    def __init__(self, db: Session) -> None:
        self._db = db

    def get_by_id(self, org_id: UUID) -> Organization | None:
        return self._db.get(Organization, org_id)

    def get_by_slug(self, slug: str) -> Organization | None:
        return self._db.scalar(select(Organization).where(Organization.slug == slug))

    def add(self, organization: Organization) -> Organization:
        self._db.add(organization)
        self._db.flush()
        return organization


class AccountRepository:
    def __init__(self, db: Session) -> None:
        self._db = db

    def get_by_id(self, account_id: UUID) -> Account | None:
        return self._db.get(Account, account_id)

    def get_by_email(self, email: str) -> Account | None:
        return self._db.scalar(select(Account).where(Account.email == email.lower()))

    def get_by_google_sub(self, google_sub: str) -> Account | None:
        return self._db.scalar(select(Account).where(Account.google_sub == google_sub))

    def add(self, account: Account) -> Account:
        self._db.add(account)
        self._db.flush()
        return account
