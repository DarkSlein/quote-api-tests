from pathlib import Path
import sys

# Добавляем корневую директорию проекта в Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

import pytest
import logging
from typing import Generator, Dict, Any
from config.settings import settings

# Настройка логирования
logging.basicConfig(level=getattr(logging, settings.log_level))

@pytest.fixture(scope="session", autouse=True)
def setup_logging():
    """Настройка логирования для всех тестов"""
    yield
    # Очистка после всех тестов

@pytest.fixture(scope="function")
def api_client() -> Generator:
    """Фикстура для API клиента"""
    from domains.api.client import APIClient
    from domains.api.endpoints.quotes import QuotesEndpoint
    
    client = APIClient()
    quotes_endpoint = QuotesEndpoint(client)
    
    yield {
        'client': client,
        'quotes': quotes_endpoint
    }
    
    client.close()

@pytest.fixture(scope="function")
def db_repository() -> Generator:
    """Фикстура для репозитория базы данных"""
    from domains.db.repositories.quotes import QuoteRepository
    from domains.db.client import PostgreSQLClient
    
    # Очищаем таблицы перед тестом
    repo = QuoteRepository()
    repo.truncate()
    
    # Вставляем тестовые данные
    _insert_test_data()
    
    yield repo
    
    # Очищаем после теста
    repo.truncate()

@pytest.fixture(scope="function")
def sample_quote_data() -> Dict[str, Any]:
    """Тестовые данные для цитаты"""
    return {
        "text": "Тестовая цитата для масштабируемого фреймворка",
        "author_name": "Тест Автор",
        "category": "тестирование",
        "source": "Тестовый фреймворк",
        "rating": 5
    }

def _insert_test_data():
    """Вставка тестовых данных в базу"""
    from domains.db.client import PostgreSQLClient
    
    conn = PostgreSQLClient.get_connection()
    try:
        # Создаём таблицы, если их нет
        create_tables = """
        CREATE TABLE IF NOT EXISTS authors (
            id SERIAL PRIMARY KEY,
            name VARCHAR(200) NOT NULL
        );
        
        CREATE TABLE IF NOT EXISTS categories (
            id SERIAL PRIMARY KEY,
            name VARCHAR(100) UNIQUE NOT NULL
        );
        
        CREATE TABLE IF NOT EXISTS quotes (
            id SERIAL PRIMARY KEY,
            text TEXT NOT NULL,
            author_id INTEGER REFERENCES authors(id),
            category_id INTEGER REFERENCES categories(id),
            source VARCHAR(500),
            rating INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """
        PostgreSQLClient.execute_query(conn, create_tables)
        
        # Вставляем тестовых авторов и категории
        PostgreSQLClient.execute_query(
            conn,
            "INSERT INTO authors (name) VALUES (%s) RETURNING id;",
            ("Тестовый Автор",)
        )
        author_id = conn.cursor().fetchone()['id']
        
        PostgreSQLClient.execute_query(
            conn,
            "INSERT INTO categories (name) VALUES (%s) RETURNING id;",
            ("тестирование",)
        )
        category_id = conn.cursor().fetchone()['id']
        
        # Вставляем тестовые цитаты
        test_quotes = [
            (author_id, category_id, "Первая тестовая цитата"),
            (author_id, category_id, "Вторая тестовая цитата"),
        ]
        
        for author_id, category_id, text in test_quotes:
            PostgreSQLClient.execute_query(
                conn,
                "INSERT INTO quotes (author_id, category_id, text) VALUES (%s, %s, %s);",
                (author_id, category_id, text)
            )
    finally:
        PostgreSQLClient.return_connection(conn)

@pytest.fixture(scope="session", autouse=True)
def cleanup_pools():
    """Очистка пулов соединений после всех тестов"""
    yield
    from domains.db.client import PostgreSQLClient
    PostgreSQLClient.close_all_connections()