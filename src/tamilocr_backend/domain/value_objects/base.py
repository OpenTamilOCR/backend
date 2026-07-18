# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field


class BaseEntity(BaseModel):
    id: str = Field(default_factory=lambda: uuid4().hex)

    def to_dict(self) -> dict[str, Any]:
        return self.model_dump()

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> BaseEntity:
        return cls(**data)

    def update_timestamp(self) -> None:
        pass
