from typing import List, Optional
from domains.db.repositories.base import BaseRepository
from domains.db.models.quote import Quote
from domains.db.models.base import BaseModel

class QuoteRepository(BaseRepository[Quote]):
    """Репозиторий для работы с цитатами"""
    
    def __init__(self):
        super().__init__(table_name="quotes", model_class=Quote)

    def get_author_by_name(self, name: str) -> Optional[BaseModel]:
        """Автор, которого API создаёт вместе с цитатой."""
        with self._connection() as conn:
            result = self._execute_query(
                conn,
                "SELECT * FROM authors WHERE name = %s LIMIT 1;",
                (name,),
                fetch=True,
            )
            return BaseModel.from_dict(dict(result[0])) if result else None

    def delete_author_by_name(self, author_name: str) -> None:
        """Удаляет автора."""
        with self._connection() as conn:
            self._execute_query(
                conn,
                "DELETE FROM authors WHERE name = %s;",
                (author_name,),
            )

    def delete_category_by_name(self, category_name: str) -> None:
        """Удаляет категорию."""
        with self._connection() as conn:
            self._execute_query(
                conn,
                "DELETE FROM categories WHERE name = %s;",
                (category_name,),
            )

    def delete_era_by_name(self, era_name: str) -> None:
        """Удаляет эру."""
        with self._connection() as conn:
            self._execute_query(
                conn,
                "DELETE FROM eras WHERE name = %s;",
                (era_name,),
            )

    def delete_quotes_and_author_by_name(self, author_name: str) -> None:
        """Удаляет тестовые цитаты автора и самого автора."""
        with self._connection() as conn:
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
    
    def get_with_authors(self, quote_id: int) -> Optional[Quote]:
        """Получение цитаты с информацией об авторе и категории"""
        with self._connection() as conn:
            query = """
                SELECT q.*, a.name as author_name, c.name as category_name
                FROM quotes q
                LEFT JOIN authors a ON q.author_id = a.id
                LEFT JOIN categories c ON q.category_id = c.id
                WHERE q.id = %s
            """
            result = self._execute_query(conn, query, (quote_id,), fetch=True)
            return Quote.from_dict(dict(result[0])) if result else None
    
    def get_all_with_authors(self, limit: int = 100, offset: int = 0) -> List[Quote]:
        """Получение всех цитат с информацией об авторах"""
        with self._connection() as conn:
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

    def count_authors_by_name(self, name: str) -> int:
        """Сколько записей в таблице authors с данным name."""
        with self._connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT COUNT(*) FROM authors WHERE name = %s",
                    (name,),
                )
                (count,) = cur.fetchone()
        return count

    def count_quotes_by_text(self, text: str) -> int:
        """Сколько цитат с данным text (без учёта автора)."""
        with self._connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT COUNT(*) FROM quotes WHERE text = %s",
                    (text,),
                )
                (count,) = cur.fetchone()
        return count

    def count_quotes_by_text_and_author(self, text: str, author: str) -> int:
        """Сколько цитат с данной парой (text, author)."""
        with self._connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT COUNT(*)
                    FROM quotes q
                    JOIN authors a ON a.id = q.author_id
                    WHERE q.text = %s AND a.name = %s
                    """,
                    (text, author),
                )
                (count,) = cur.fetchone()
        return count

    def count_quotes_without_author_by_text(self, text: str) -> int:
        """Сколько цитат с данным text и author_id IS NULL."""
        with self._connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT COUNT(*) FROM quotes "
                    "WHERE text = %s AND author_id IS NULL",
                    (text,),
                )
                (count,) = cur.fetchone()
        return count

    def count_quotes_with_null_text(self) -> int:
        """Сколько цитат с text IS NULL или пустым text."""
        with self._connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT COUNT(*) FROM quotes "
                    "WHERE text IS NULL OR text = ''"
                )
                (count,) = cur.fetchone()
        return count

    def count_all_quotes(self) -> int:
        """Сколько всего цитат."""
        with self._connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT COUNT(*) FROM quotes "
                )
                (count,) = cur.fetchone()
        return count

    def delete_quote_by_id(self, id: str) -> None:
        """Удаляет цитату по id.
        """
        with self._connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "DELETE FROM quotes "
                    "WHERE id = %s",
                    (id,),
                )

    def delete_quotes_by_text(self, text: str) -> int:
        """Удаляет все цитаты с данным text.

        Возвращает число удалённых.
        """
        with self._connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "DELETE FROM quotes "
                    "WHERE text = %s",
                    (text,),
                )
                deleted = cur.rowcount
        return deleted

    def delete_quotes_with_null_text(self) -> int:
        """Удаляет цитаты с text IS NULL или пустым.

        Возвращает число удалённых. Best-effort cleanup в CR-06:
        если сервер по багу создал такую запись, тест упал,
        но БД должна остаться чистой для других.
        """
        with self._connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "DELETE FROM quotes WHERE text IS NULL OR text = ''"
                )
                deleted = cur.rowcount
        return deleted

    def search_by_text(self, search_term: str, limit: int = 50) -> List[Quote]:
        """Поиск цитат по тексту"""
        with self._connection() as conn:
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