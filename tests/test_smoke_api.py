import pytest
import uuid
from datetime import datetime

from utils.helpers import expect, get_json, assert_status
from domains.api.endpoints.base import APIError

@pytest.mark.smoke
class TestSmokeAPI:
    """Smoke-тесты"""

    def test_health_returns_correct_info(self, api_client):
        """Тест здоровья сервиса"""
        result = get_json(api_client.smoke.health())

        expect(result, status="ok", service="Quote API")

    def test_admin_health_returns_correct_info(self, api_client):
        """Тест здоровья сервиса (админ)"""
        result = get_json(api_client.smoke.admin_health())

        expect(result, status="healthy", service="quote-api")

        ts = result["timestamp"]
        assert isinstance(ts, str), f"timestamp должен быть строкой, получено {type(ts).__name__}: {ts!r}"
        try:
            parsed = datetime.fromisoformat(ts.replace("Z", "+00:00"))
        except ValueError:
            pytest.fail(f"timestamp не ISO-8601: {ts!r}. Полный ответ: {result}")

    def test_docs_returns_swagger_ui(self, api_client):
        """Тест на доки Swagger"""
        response = api_client.smoke.docs()

        assert response.status_code == 200, (
            f"GET /api/docs вернул {response.status_code}: {response.text[:200]}"
        )
        assert "text/html" in response.headers.get("content-type", ""), (
            f"Ожидался text/html, получен {response.headers.get('content-type')!r}"
        )

        body = response.text
        assert "swagger-ui" in body.lower(), (
            f"В ответе нет маркера 'swagger-ui'. Начало ответа: {body[:300]!r}"
        )

    def test_quotes_returns_200(self, api_client):
        """Тест здоровья сервиса"""
        response = api_client.quotes.get_all()

        assert_status(response, 200)

    def test_unknown_path_returns_404(self, api_client):
        """
        GET на несуществующий путь должен вернуть 404 JSON от самого API,
        а не HTML-страницу от прокси/nginx и не 200 с заглушкой.
        """
        path = f"/api/v1/definitely-not-a-route-{uuid.uuid4().hex}"
        response = api_client.client.request("GET", path)

        assert_status(response, 404)
        
        assert "application/json" in response.headers.get("content-type", ""), (
            f"404 должен быть JSON, а не HTML. "
            f"Content-Type: {response.headers.get('content-type')!r}. "
            f"Тело: {response.text[:300]!r}"
        )
        body = response.json()
        assert "detail" in body or "error" in body, (
            f"Тело 404 не соответствует контракту ошибки. Тело: {body}"
        )