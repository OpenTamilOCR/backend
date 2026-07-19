from __future__ import annotations

from tamilocr_backend.shared.utils import (
    generate_id,
    is_tamil_char,
    normalize_tamil_text,
    sanitize_filename,
    tamil_character_coverage,
    utc_now,
)


def test_generate_id():
    id1 = generate_id()
    id2 = generate_id()
    assert isinstance(id1, str)
    assert len(id1) == 32  # uuid4 hex
    assert id1 != id2


def test_utc_now():
    now = utc_now()
    assert now.tzinfo is not None


def test_normalize_tamil_text_unchanged():
    text = 'தமிழ்'
    assert normalize_tamil_text(text) == text


def test_is_tamil_char():
    assert is_tamil_char('அ') is True
    assert is_tamil_char('a') is False
    assert is_tamil_char('') is False
    assert is_tamil_char('ab') is False


def test_tamil_character_coverage():
    text = 'அஆஇஈஉ'  # Some tamil chars
    coverage = tamil_character_coverage(text)
    assert 0.0 < coverage < 1.0


def test_tamil_character_coverage_no_tamil():
    assert tamil_character_coverage('hello world') == 0.0


def test_sanitize_filename_removes_special_chars():
    assert sanitize_filename('hello/world:test.txt') == 'hello_world_test.txt'


def test_sanitize_filename_truncates_long():
    long_name = 'a' * 300 + '.txt'
    result = sanitize_filename(long_name)
    assert len(result) <= 255
    assert result.endswith('.txt')


def test_sanitize_filename_no_extension():
    name = 'a' * 300
    result = sanitize_filename(name)
    assert len(result) <= 255
