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
    def __init__(self):
        self.quote_ids = []
        self.authors = []
        self.quote_texts = []

    def quote_id(self, qid: str):
        if qid:
            self.quote_ids.append(qid)

    def author(self, name: str):
        if name:
            self.authors.append(name)

    def quote_by_text(self, text: str):
        if text:
            self.quote_texts.append(text)

@pytest.fixture(scope="session", autouse=True)
def setup_logging():
    """Настройка логирования для всех тестов"""
    yield
    # Очистка после всех тестов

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
def db_cleanup(db_repository):
    """Единый трекер для очистки тестовых данных напрямую через БД."""
    tracker = DbCleanupTracker()
    yield tracker

    # 1. Сначала удаляем конкретные цитаты по ID
    for qid in reversed(tracker.quote_ids):
        try:
            db_repository.delete_quote_by_id(qid)
        except Exception:
            logger.exception("Cleanup failed for quote id=%s", qid)

    # 2. Удаляем цитаты по тексту (актуально для тестов на дубликаты)
    for text in reversed(tracker.quote_texts):
        try:
            db_repository.delete_quotes_by_text(text)
        except Exception:
            logger.exception("Cleanup failed for quote text=%r", text)

    # 3. В конце удаляем авторов и их оставшиеся цитаты
    for author in reversed(tracker.authors):
        try:
            db_repository.delete_quotes_and_author_by_name(author)
        except Exception:
            logger.exception("Cleanup failed for author=%r", author)