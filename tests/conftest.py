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

@dataclass
class API:
    client: APIClient
    quotes: QuotesEndpoint
    smoke: SmokeEndpoint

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
        "language": "ru",
        "rating": 5,
    }
    yield data
    db_repository.delete_quotes_and_author_by_name(data["author"])

@pytest.fixture(scope="session", autouse=True)
def cleanup_pools():
    """Очистка пулов соединений после всех тестов"""
    yield
    from domains.db.client import PostgreSQLClient
    PostgreSQLClient.close_all_connections()
