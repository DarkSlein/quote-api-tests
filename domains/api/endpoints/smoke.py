from typing import Dict
from domains.api.endpoints.base import BaseEndpoint

class SmokeEndpoint(BaseEndpoint):
    """Эндпоинты для smoke-тестирования"""
    
    def __init__(self, client):
        super().__init__(client)
    
    def health(self) -> Dict:
        """Проверка здоровья сервиса"""
        return self.client.request("GET", "/health")

    def admin_health(self) -> str:
        """Ещё одна проверка здоровья сервиса"""
        return self.client.request("GET", "/api/v1/admin/health")

    def docs(self) -> str:
        """Документация Swagger"""
        return self.client.request("GET", "/api/docs")