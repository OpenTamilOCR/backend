# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field

from tamilocr_backend.shared.utils import generate_id


class BaseEntity(BaseModel):
    id: str = Field(default_factory=lambda: generate_id())

    def to_dict(self) -> dict[str, Any]:
        return self.model_dump()

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> BaseEntity:
        return cls(**data)

    def update_timestamp(self) -> None:
        pass
