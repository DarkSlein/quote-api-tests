import psycopg2
from psycopg2.extras import DictCursor
from psycopg2.pool import SimpleConnectionPool
from typing import Optional, List
import logging
from config.settings import settings

logger = logging.getLogger(__name__)

class PostgreSQLClient:
    """Базовый клиент для работы с PostgreSQL"""
    
    _pool: Optional[SimpleConnectionPool] = None
    
    @classmethod
    def get_pool(cls) -> SimpleConnectionPool:
        """Получение пула соединений (Singleton)"""
        if cls._pool is None:
            cls._pool = SimpleConnectionPool(
                minconn=settings.db_pool_min,
                maxconn=settings.db_pool_max,
                host=settings.db_host,
                port=settings.db_port,
                dbname=settings.db_name,
                user=settings.db_user,
                password=settings.db_password
            )
            logger.info(f"Создан пул соединений: {settings.db_host}:{settings.db_port}/{settings.db_name}")
        return cls._pool
    
    @classmethod
    def get_connection(cls):
        """Получение соединения из пула"""
        pool = cls.get_pool()
        return pool.getconn()
    
    @classmethod
    def return_connection(cls, conn):
        """Возврат соединения в пул"""
        pool = cls.get_pool()
        pool.putconn(conn)
    
    @classmethod
    def close_all_connections(cls):
        """Закрытие всех соединений (для тестов)"""
        if cls._pool:
            cls._pool.closeall()
            cls._pool = None
            logger.info("Все соединения закрыты")
    
    @staticmethod
    def execute_query(conn, query: str, params: tuple = None, fetch: bool = False):
        """Выполнение SQL-запроса"""
        cursor = conn.cursor(cursor_factory=DictCursor)
        try:
            cursor.execute(query, params)
            conn.commit()
            if fetch:
                return cursor.fetchall()
        except psycopg2.Error as e:
            conn.rollback()
            logger.error(f"Ошибка выполнения запроса: {e}")
            raise
        finally:
            cursor.close()
    
    @staticmethod
    def execute_many(conn, query: str, params_list: List[tuple]):
        """Массовая вставка данных"""
        cursor = conn.cursor()
        try:
            cursor.executemany(query, params_list)
            conn.commit()
        except psycopg2.Error as e:
            conn.rollback()
            logger.error(f"Ошибка массовой вставки: {e}")
            raise
        finally:
            cursor.close()