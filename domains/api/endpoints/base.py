from domains.api.client import APIClient

class APIError(Exception):
    def __init__(self, status_code: int, body: str):
        self.status_code = status_code
        self.body = body
        super().__init__(f"HTTP {status_code}: {body}")

class BaseEndpoint:
    """Базовый класс для всех эндпоинтов API"""
    
    def __init__(self, client: APIClient, endpoint_prefix: str = ""):
        self.client = client
        self.endpoint_prefix = endpoint_prefix
    
    def _handle_response(self, response, expected_status: int = 200):
        """Обработка ответа API"""
        if response.status_code != expected_status:
            raise APIError(response.status_code, response.text)
        return response