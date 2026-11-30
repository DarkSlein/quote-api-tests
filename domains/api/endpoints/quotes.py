from typing import Dict, Any, Optional, List
from domains.api.endpoints.base import BaseEndpoint

class QuotesEndpoint(BaseEndpoint):
    """Эндпоинты для работы с цитатами"""
    
    def __init__(self, client):
        super().__init__(client)
    
    def get_all(self, params: Optional[Dict] = None, **kwargs) -> List[Dict]:
        """Получение всех цитат"""
        return self.client.request("GET", "/api/v1/quotes/", params=params, **kwargs)
    
    def get_by_id(self, quote_id: int, **kwargs) -> Dict:
        """Получение цитаты по ID"""
        return self.client.request("GET", f"/api/v1/quotes/{quote_id}", **kwargs)
    
    def get_random(self, params: Optional[Dict] = None, **kwargs) -> Dict:
        """Получение случайной цитаты"""
        return self.client.request("GET", f"/api/v1/quotes/random/", params=params, **kwargs)
    
    def create(self, quote_data: Dict[str, Any], **kwargs) -> Dict:
        """Создание цитаты"""
        return self.client.request("POST", "/api/v1/quotes/", json=quote_data, **kwargs)
    
    def delete(self, quote_id: int, **kwargs) -> Dict:
        """Удаление цитаты"""
        return self.client.request("DELETE", f"/api/v1/quotes/{quote_id}", **kwargs)
    
    def rate(self, quote_id: int, action: str = "increment", **kwargs) -> Dict:
        """Оценка цитаты"""
        return self.client.request(
            "PATCH", 
            f"/api/v1/quotes/{quote_id}/rate", 
            json={"action": action},
            **kwargs
        )