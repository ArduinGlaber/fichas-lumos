"""Instala un fixture sintético solo durante las pruebas; nunca en la app."""
from pathlib import Path

import pytest

PYTHON_ROOT = Path(__file__).resolve().parents[1]
FIXTURE = Path(__file__).resolve().parent / 'fixtures' / 'clientes.json'
TARGET = PYTHON_ROOT / 'clientes.json'


@pytest.fixture(scope='session', autouse=True)
def synthetic_seed_for_tests():
    original = TARGET.read_bytes() if TARGET.exists() else None
    TARGET.write_bytes(FIXTURE.read_bytes())
    try:
        yield
    finally:
        if original is None:
            TARGET.unlink(missing_ok=True)
        else:
            TARGET.write_bytes(original)
