from __future__ import annotations

import tempfile
from pathlib import Path

import pytest

from tamilocr_backend.infrastructure.storage.base import StorageError
from tamilocr_backend.infrastructure.storage.local import LocalStorage


@pytest.fixture
def storage():
    tmp = tempfile.mkdtemp()
    yield LocalStorage(Path(tmp))
    import shutil

    shutil.rmtree(tmp)


@pytest.mark.asyncio
async def test_store_and_retrieve(storage):
    path = await storage.store('test/hello.txt', b'Hello World', 'text/plain')
    assert path is not None

    data = await storage.retrieve('test/hello.txt')
    assert data == b'Hello World'


@pytest.mark.asyncio
async def test_exists(storage):
    await storage.store('test/exists.txt', b'data')
    assert await storage.exists('test/exists.txt') is True
    assert await storage.exists('test/nonexistent.txt') is False


@pytest.mark.asyncio
async def test_delete(storage):
    await storage.store('test/to-delete.txt', b'data')
    assert await storage.exists('test/to-delete.txt') is True
    await storage.delete('test/to-delete.txt')
    assert await storage.exists('test/to-delete.txt') is False


@pytest.mark.asyncio
async def test_list(storage):
    await storage.store('dir/a.txt', b'a')
    await storage.store('dir/b.txt', b'b')
    await storage.store('dir/sub/c.txt', b'c')

    items = await storage.list('dir/')
    assert len(items) >= 3


@pytest.mark.asyncio
async def test_list_empty_prefix(storage):
    items = await storage.list('nonexistent/')
    assert items == []


@pytest.mark.asyncio
async def test_delete_prefix(storage):
    await storage.store('dir/a.txt', b'a')
    await storage.store('dir/b.txt', b'b')
    await storage.delete_prefix('dir/')
    assert await storage.exists('dir/a.txt') is False


@pytest.mark.asyncio
async def test_get_url(storage):
    await storage.store('test/file.txt', b'data')
    url = await storage.get_url('test/file.txt')
    assert 'test/file.txt' in url


@pytest.mark.asyncio
async def test_path_traversal_prevention(storage):
    with pytest.raises(StorageError, match='Path traversal'):
        await storage.store('../outside.txt', b'data')


@pytest.mark.asyncio
async def test_path_traversal_on_retrieve(storage):
    with pytest.raises(StorageError, match='Path traversal'):
        await storage.retrieve('../../etc/passwd')


@pytest.mark.asyncio
async def test_retrieve_nonexistent(storage):
    with pytest.raises(StorageError, match='File not found'):
        await storage.retrieve('nonexistent/file.txt')


@pytest.mark.asyncio
async def test_large_file(storage):
    data = b'x' * 10_000_000
    await storage.store('test/large.bin', data)
    retrieved = await storage.retrieve('test/large.bin')
    assert len(retrieved) == 10_000_000


@pytest.mark.asyncio
async def test_nested_directory_creation(storage):
    await storage.store('a/b/c/d/e/f/g/file.txt', b'nested')
    assert await storage.exists('a/b/c/d/e/f/g/file.txt') is True


@pytest.mark.asyncio
async def test_delete_nonexistent(storage):
    await storage.delete('nonexistent.txt')  # Should not raise
