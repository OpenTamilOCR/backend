# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from sqlalchemy import JSON, Boolean, String
from sqlalchemy.orm import Mapped, mapped_column

from tamilocr_backend.infrastructure.database.base import Base, TimestampMixin


class OrganizationModel(Base, TimestampMixin):
    __tablename__ = 'organizations'

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    name: Mapped[str] = mapped_column(String(256), nullable=False)
    slug: Mapped[str] = mapped_column(String(256), unique=True, nullable=False, index=True)
    description: Mapped[str] = mapped_column(String(512), default='')
    avatar_url: Mapped[str] = mapped_column(String(512), default='')
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    owner_id: Mapped[str] = mapped_column(String(64), nullable=False)
    settings: Mapped[dict] = mapped_column(JSON, default=dict)


class TeamModel(Base, TimestampMixin):
    __tablename__ = 'teams'

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    name: Mapped[str] = mapped_column(String(256), nullable=False)
    description: Mapped[str] = mapped_column(String(512), default='')
    organization_id: Mapped[str] = mapped_column(String(64), nullable=False)


class MembershipModel(Base, TimestampMixin):
    __tablename__ = 'memberships'

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[str] = mapped_column(String(64), nullable=False)
    organization_id: Mapped[str] = mapped_column(String(64), nullable=False)
    team_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    role: Mapped[str] = mapped_column(String(32), nullable=False)
