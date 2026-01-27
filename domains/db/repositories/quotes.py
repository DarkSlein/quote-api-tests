from typing import List, Optional, Dict, Any
from domains.db.repositories.base import BaseRepository
from domains.db.models.quote import Quote

class QuoteRepository(BaseRepository[Quote]):
    """Репозиторий для работы с цитатами"""
    
    def __init__(self):
        super().__init__(table_name="quotes", model_class=Quote)
    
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