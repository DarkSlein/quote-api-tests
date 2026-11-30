from contextlib import contextmanager
from typing import TypeVar, Generic, List, Optional
from domains.db.client import PostgreSQLClient
from domains.db.models.base import BaseModel

T = TypeVar('T', bound=BaseModel)

class BaseRepository(Generic[T]):
    """Базовый репозиторий для работы с сущностями"""
    
    def __init__(self, table_name: str, model_class):
        self.table_name = table_name
        self.model_class = model_class

    def _get_connection(self):
        return PostgreSQLClient.get_connection()

    def _return_connection(self, conn):
        PostgreSQLClient.return_connection(conn)

    def _execute_query(self, conn, query: str, params: tuple = None, fetch: bool = False):
        return PostgreSQLClient.execute_query(conn, query, params, fetch)

    @contextmanager
    def _connection(self):
        """Соединение из пула с гарантированным возвратом и транзакцией.

        - commit при успешном выходе из блока;
        - rollback при исключении;
        - return_connection в finally (всегда).

        Использование:
            with self._connection() as conn:
                with conn.cursor() as cur:
                    cur.execute("DELETE ...")
                    deleted = cur.rowcount
            return deleted
        """
        conn = self._get_connection()
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            self._return_connection(conn)

    def get_by_id(self, entity_id: int) -> Optional[T]:
        """Получение сущности по ID"""
        conn = PostgreSQLClient.get_connection()
        try:
            query = f"SELECT * FROM {self.table_name} WHERE id = %s"
            result = PostgreSQLClient.execute_query(conn, query, (entity_id,), fetch=True)
            return self.model_class.from_dict(dict(result[0])) if result else None
        finally:
            PostgreSQLClient.return_connection(conn)
    
    def get_all(self, limit: int = 100, offset: int = 0) -> List[T]:
        """Получение всех сущностей"""
        conn = PostgreSQLClient.get_connection()
        try:
            query = f"SELECT * FROM {self.table_name} ORDER BY id LIMIT %s OFFSET %s"
            results = PostgreSQLClient.execute_query(conn, query, (limit, offset), fetch=True)
            return [self.model_class.from_dict(dict(row)) for row in results]
        finally:
            PostgreSQLClient.return_connection(conn)
    
    def create(self, entity: T) -> T:
        """Создание новой сущности"""
        conn = PostgreSQLClient.get_connection()
        try:
            data = entity.to_dict()
            data.pop('id', None)  # ID генерируется базой
            
            columns = ', '.join(data.keys())
            placeholders = ', '.join(['%s'] * len(data))
            values = tuple(data.values())
            
            query = f"INSERT INTO {self.table_name} ({columns}) VALUES ({placeholders}) RETURNING id"
            result = PostgreSQLClient.execute_query(conn, query, values, fetch=True)
            
            entity.id = result[0]['id']
            return entity
        finally:
            PostgreSQLClient.return_connection(conn)
    
    def delete(self, entity_id: int) -> bool:
        """Удаление сущности по ID"""
        conn = PostgreSQLClient.get_connection()
        try:
            query = f"DELETE FROM {self.table_name} WHERE id = %s RETURNING id"
            result = PostgreSQLClient.execute_query(conn, query, (entity_id,), fetch=True)
            return len(result) > 0
        finally:
            PostgreSQLClient.return_connection(conn)
    
    def truncate(self) -> None:
        """Очистка таблицы (для тестов)"""
        conn = PostgreSQLClient.get_connection()
        try:
            query = f"TRUNCATE TABLE {self.table_name} RESTART IDENTITY CASCADE"
            PostgreSQLClient.execute_query(conn, query)
        finally:
            PostgreSQLClient.return_connection(conn)