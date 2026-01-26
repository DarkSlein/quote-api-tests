from domains.api.client import APIClient

class BaseEndpoint:
    """Базовый класс для всех эндпоинтов API"""
    
    def __init__(self, client: APIClient, endpoint_prefix: str = ""):
        self.client = client
        self.endpoint_prefix = endpoint_prefix
    
    def _build_url(self, path: str) -> str:
        """Построение полного URL"""
        return f"{self.endpoint_prefix}/{path.lstrip('/')}"
    
    def _handle_response(self, response, expected_status: int = 200):
        """Обработка ответа API"""
        if response.status_code != expected_status:
            raise ValueError(
                f"Неожиданный статус: {response.status_code}. "
                f"Тело ответа: {response.text}"
            )
        return response.json() if response.content else {}