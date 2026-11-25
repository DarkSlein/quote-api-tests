import httpx
import logging
from typing import Optional
from config.settings import settings

logger = logging.getLogger(__name__)

class APIClient:
    """Базовый HTTP-клиент для работы с API"""
    
    def __init__(self, base_url: Optional[str] = None, timeout: Optional[float] = None):
        self.base_url = base_url or settings.api_base_url
        self.timeout = timeout or settings.api_timeout
        self.client = httpx.Client(
            base_url=self.base_url.rstrip('/'),
            timeout=self.timeout,
            follow_redirects=True,
        )
        logger.info(f"API клиент инициализирован: {self.base_url}")
    
    def request(self, method: str, endpoint: str, **kwargs) -> httpx.Response:
        """Выполнение HTTP-запроса"""
        logger.debug(f"{method} {endpoint}")
        response = self.client.request(method, endpoint, **kwargs)
        logger.debug(f"Ответ: {response.status_code}")
        return response
    
    def close(self):
        """Закрытие клиента"""
        self.client.close()
        logger.info("API клиент закрыт")