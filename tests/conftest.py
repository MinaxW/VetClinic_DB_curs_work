import sys
from pathlib import Path

# Делаем import app.* доступным
ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pytest

from app.core.db import Session

# Сессия SQLAlchemy для БД-тестов
# По завершении — rollback, чтобы не засорять БД тестовыми данными
@pytest.fixture()
def session():
    s = Session()
    try:
        yield s
    finally:
        s.rollback()
        s.close()