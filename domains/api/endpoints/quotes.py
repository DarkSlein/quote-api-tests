from typing import Dict, Any, Optional, List
from domains.api.endpoints.base import BaseEndpoint

class QuotesEndpoint(BaseEndpoint):
    """Эндпоинты для работы с цитатами"""
    
    def __init__(self, client):
        super().__init__(client, endpoint_prefix="/api/quotes")
    
    def get_all(self, params: Optional[Dict] = None) -> List[Dict]:
        """GET /api/quotes - получение всех цитат"""
        response = self.client.request("GET", self.endpoint_prefix, params=params)
        return self._handle_response(response, 200)
    
    def get_by_id(self, quote_id: int) -> Dict:
        """GET /api/quotes/{id} - получение цитаты по ID"""
        response = self.client.request("GET", f"{self.endpoint_prefix}/{quote_id}")
        return self._handle_response(response, 200)
    
    def get_random(self, params: Optional[Dict] = None) -> Dict:
        """GET /api/quotes/random - получение случайной цитаты"""
        response = self.client.request("GET", f"{self.endpoint_prefix}/random", params=params)
        return self._handle_response(response, 200)
    
    def create(self, quote_data: Dict[str, Any]) -> Dict:
        """POST /api/quotes - создание цитаты"""
        response = self.client.request("POST", self.endpoint_prefix, json=quote_data)
        return self._handle_response(response, 201)
    
    def update(self, quote_id: int, update_data: Dict[str, Any]) -> Dict:
        """PATCH /api/quotes/{id} - обновление цитаты"""
        response = self.client.request("PATCH", f"{self.endpoint_prefix}/{quote_id}", json=update_data)
        return self._handle_response(response, 200)
    
    def delete(self, quote_id: int) -> Dict:
        """DELETE /api/quotes/{id} - удаление цитаты"""
        response = self.client.request("DELETE", f"{self.endpoint_prefix}/{quote_id}")
        return self._handle_response(response, 200)
    
    def rate(self, quote_id: int, action: str = "increment") -> Dict:
        """PATCH /api/quotes/{id}/rate - оценка цитаты"""
        response = self.client.request(
            "PATCH", 
            f"{self.endpoint_prefix}/{quote_id}/rate", 
            json={"action": action}
        )
        return self._handle_response(response, 200)