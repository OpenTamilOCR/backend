# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import unicodedata
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4


def generate_id() -> str:
    return uuid4().hex


def utc_now() -> datetime:
    return datetime.now(UTC)


def normalize_tamil_text(text: str) -> str:
    return unicodedata.normalize('NFC', text)


def is_tamil_char(char: str) -> bool:
    if len(char) != 1:
        return False
    cp = ord(char)
    return 0x0B80 <= cp <= 0x0BFF


def tamil_character_coverage(text: str) -> float:
    tamil_chars = set()
    for char in text:
        if is_tamil_char(char):
            tamil_chars.add(char)
    total_tamil_chars = 247
    return len(tamil_chars) / total_tamil_chars


def sanitize_filename(filename: str) -> str:
    import re

    filename = re.sub(r'[^\w\-_.]', '_', filename)
    if len(filename) > 255:
        name, ext = filename.rsplit('.', 1) if '.' in filename else (filename, '')
        filename = f'{name[:250]}.{ext}'
    return filename


def paginate(
    items: list,
    total: int,
    offset: int = 0,
    limit: int = 20,
    cursor: str | None = None,
) -> dict[str, Any]:
    result: dict[str, Any] = {
        'data': items,
        'meta': {
            'total_count': total,
        },
        'pagination': {
            'page_size': limit,
            'has_more': (offset + limit) < total,
        },
    }
    if cursor:
        result['pagination']['cursor'] = cursor
    return result
