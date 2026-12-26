from dataclasses import dataclass
from pathlib import Path
import sys
import uuid

# Добавляем корневую директорию проекта в Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

import pytest
import logging
from typing import Generator, Dict, Any
from config.settings import settings

from utils.assertions import assert_uuid
from utils.helpers import assert_status, get_json

from domains.api.client import APIClient
from domains.api.endpoints.quotes import QuotesEndpoint
from domains.api.endpoints.smoke import SmokeEndpoint

# Настройка логирования
logging.basicConfig(level=getattr(logging, settings.log_level))
logger = logging.getLogger(__name__)

@dataclass
class API:
    client: APIClient
    quotes: QuotesEndpoint
    smoke: SmokeEndpoint

class DbCleanupTracker:
    def __init__(self, db_repository):
        self.db_repository = db_repository
        self.quote_ids = []
        self.authors = []
        self.categories = []
        self.eras = []
        self.quote_texts = []

    def quote_id(self, qid: str):
        if qid:
            self.quote_ids.append(qid)

    def author(self, name: str):
        if name:
            self._delete_author(name)
            self.authors.append(name)

    def category(self, name: str):
        if name:
            self._delete_category(name)
            self.categories.append(name)

    def era(self, name: str):
        if name:
            self._delete_era(name)
            self.eras.append(name)

    def quote_by_text(self, text: str):
        if text:
            self._delete_quote_by_text(text)
            self.quote_texts.append(text)

    def cleanup_all(self):
        """Полная очистка всех зарегистрированных данных (вызывается в конце теста)."""
        # 1. Сначала удаляем конкретные цитаты по ID
        for qid in reversed(self.quote_ids):
            self._delete_quote_by_id(qid)

        # 2. Удаляем цитаты по тексту
        for text in reversed(self.quote_texts):
            self._delete_quote_by_text(text)

        # 3. В конце удаляем авторов и их оставшиеся цитаты
        for author in reversed(self.authors):
            self._delete_author(author)

    def _delete_quote_by_id(self, qid: str):
        try:
            self.db_repository.delete_quote_by_id(qid)
        except Exception:
            logger.exception("Cleanup failed for quote id=%s", qid)

    def _delete_quote_by_text(self, text: str):
        try:
            self.db_repository.delete_quotes_by_text(text)
        except Exception:
            logger.exception("Cleanup failed for quote text=%r", text)

    def _delete_author(self, name: str):
        try:
            self.db_repository.delete_author_by_name(name)
        except Exception:
            logger.exception("Cleanup failed for author=%r", name)

    def _delete_category(self, name: str):
        try:
            self.db_repository.delete_category_by_name(name)
        except Exception:
            logger.exception("Cleanup failed for category=%r", name)

    def _delete_era(self, name: str):
        try:
            self.db_repository.delete_era_by_name(name)
        except Exception:
            logger.exception("Cleanup failed for era=%r", name)

@pytest.fixture(scope="session", autouse=True)
def setup_logging():
    """Настройка логирования для всех тестов"""
    yield
    # Очистка после всех тестов

@pytest.fixture(scope="session", autouse=True)
def assert_db_clean_at_start():
    """Падаем сразу, если БД не пуста — утечка из прошлого прогона."""
    from domains.db.repositories.quotes import QuoteRepository

    repo = QuoteRepository()
    count = repo.count_all_quotes()
    if count > 0:
        pytest.fail(
            f"БД не пуста на старте сессии: {count} цитат. "
            f"Прошлый прогон оставил мусор — сначала вычистите БД."
        )

@pytest.fixture(scope="function")
def api_client() -> Generator:
    """Фикстура для API клиента"""
   
    client = APIClient()
    
    yield API(
        client=client,
        quotes=QuotesEndpoint(client),
        smoke=SmokeEndpoint(client),
    )
    
    client.close()

@pytest.fixture(scope="function")
def db_repository() -> Generator:
    """Фикстура для репозитория базы данных"""
    from domains.db.repositories.quotes import QuoteRepository

    yield QuoteRepository()

@pytest.fixture
def db_cleanup(db_repository):
    """Единый трекер для очистки тестовых данных напрямую через БД."""
    tracker = DbCleanupTracker(db_repository)
    yield tracker
    tracker.cleanup_all()

@pytest.fixture(scope="function")
def sample_quote_data(db_repository) -> Generator[Dict[str, Any], None, None]:
    """Уникальные тестовые данные; автор создаётся API при POST цитаты."""
    suffix = uuid.uuid4().hex[:8]
    data = {
        "text": f"Тестовая цитата для масштабируемого фреймворка {suffix}",
        "author": f"Тест Автор {suffix}",
        "category": "тестирование",
        "era": "Современность",
        "source": "Тестовый фреймворк",
        "language": "ru"
    }
    return data

@pytest.fixture
def create_quote(api_client, db_cleanup):
    """Фабрика: создаёт цитату с уникальным payload и регистрирует очистку.

    Возвращает (data, payload).
    """
    def _create(**overrides):
        suffix = uuid.uuid4().hex[:8]
        payload = {
            "text": f"Тестовая цитата {suffix}",
            "author": f"Тест Автор {suffix}",
            "category": "тестирование",
            "era": "Современность",
            "source": "Тестовый фреймворк",
            "language": "ru",
        }
        payload.update(overrides)

        # cleanup до создания — на случай частичного провала POST
        db_cleanup.author(payload.get("author"))
        db_cleanup.category(payload.get("category"))
        db_cleanup.era(payload.get("era"))
        db_cleanup.quote_by_text(payload["text"])

        resp = api_client.quotes.create(payload)
        assert_status(resp, 201)

        data = get_json(resp)
        qid = data.get("id")
        assert_uuid(qid, "id")
        db_cleanup.quote_id(qid)

        return data, payload
    return _create


@pytest.fixture
def created_quote(create_quote):
    """Одна созданная цитата: (quote_id, payload)."""
    data, payload = create_quote()
    return data["id"], payload