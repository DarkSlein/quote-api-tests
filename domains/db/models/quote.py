from typing import Optional
from datetime import datetime
from .base import BaseModel

class Quote(BaseModel):
    """Модель цитаты"""
    
    def __init__(
        self,
        id: Optional[int] = None,
        text: str = "",
        author_id: Optional[int] = None,
        author_name: Optional[str] = None,
        category_id: Optional[int] = None,
        category_name: Optional[str] = None,
        source: Optional[str] = None,
        rating: int = 0,
        created_at: Optional[datetime] = None,
        updated_at: Optional[datetime] = None
    ):
        super().__init__(
            id=id,
            text=text,
            author_id=author_id,
            author_name=author_name,
            category_id=category_id,
            category_name=category_name,
            source=source,
            rating=rating,
            created_at=created_at or datetime.now(),
            updated_at=updated_at or datetime.now()
        )