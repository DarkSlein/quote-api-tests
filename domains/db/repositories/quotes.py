from typing import List, Optional, Dict, Any
from domains.db.repositories.base import BaseRepository
from domains.db.models.quote import Quote
from domains.db.models.base import BaseModel

class QuoteRepository(BaseRepository[Quote]):
    """Репозиторий для работы с цитатами"""
    
    def __init__(self):
        super().__init__(table_name="quotes", model_class=Quote)

    def get_author_by_name(self, name: str) -> Optional[BaseModel]:
        """Автор, которого API создаёт вместе с цитатой."""
        conn = self._get_connection()
        try:
            result = self._execute_query(
                conn,
                "SELECT * FROM authors WHERE name = %s LIMIT 1;",
                (name,),
                fetch=True,
            )
            return BaseModel.from_dict(dict(result[0])) if result else None
        finally:
            self._return_connection(conn)

    def delete_quotes_and_author_by_name(self, author_name: str) -> None:
        """Удаляет тестовые цитаты автора и самого автора."""
        conn = self._get_connection()
        try:
            self._execute_query(
                conn,
                """
                DELETE FROM quote_stats
                WHERE quote_id IN (
                    SELECT q.id FROM quotes q
                    JOIN authors a ON q.author_id = a.id
                    WHERE a.name = %s
                );
                """,
                (author_name,),
            )
            self._execute_query(
                conn,
                """
                DELETE FROM quotes
                WHERE author_id IN (SELECT id FROM authors WHERE name = %s);
                """,
                (author_name,),
            )
            self._execute_query(
                conn,
                "DELETE FROM authors WHERE name = %s;",
                (author_name,),
            )
        finally:
            self._return_connection(conn)
    
    def get_with_authors(self, quote_id: int) -> Optional[Quote]:
        """Получение цитаты с информацией об авторе и категории"""
        conn = self._get_connection()
        try:
            query = """
                SELECT q.*, a.name as author_name, c.name as category_name
                FROM quotes q
                LEFT JOIN authors a ON q.author_id = a.id
                LEFT JOIN categories c ON q.category_id = c.id
                WHERE q.id = %s
            """
            result = self._execute_query(conn, query, (quote_id,), fetch=True)
            return Quote.from_dict(dict(result[0])) if result else None
        finally:
            self._return_connection(conn)
    
    def get_all_with_authors(self, limit: int = 100, offset: int = 0) -> List[Quote]:
        """Получение всех цитат с информацией об авторах"""
        conn = self._get_connection()
        try:
            query = """
                SELECT q.*, a.name as author_name, c.name as category_name
                FROM quotes q
                LEFT JOIN authors a ON q.author_id = a.id
                LEFT JOIN categories c ON q.category_id = c.id
                ORDER BY q.id
                LIMIT %s OFFSET %s
            """
            results = self._execute_query(conn, query, (limit, offset), fetch=True)
            return [Quote.from_dict(dict(row)) for row in results]
        finally:
            self._return_connection(conn)
    
    def search_by_text(self, search_term: str, limit: int = 50) -> List[Quote]:
        """Поиск цитат по тексту"""
        conn = self._get_connection()
        try:
            query = """
                SELECT q.*, a.name as author_name, c.name as category_name
                FROM quotes q
                LEFT JOIN authors a ON q.author_id = a.id
                LEFT JOIN categories c ON q.category_id = c.id
                WHERE q.text ILIKE %s
                ORDER BY q.id
                LIMIT %s
            """
            results = self._execute_query(
                conn, query, (f'%{search_term}%', limit), fetch=True
            )
            return [Quote.from_dict(dict(row)) for row in results]
        finally:
            self._return_connection(conn)