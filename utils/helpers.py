from httpx import Response
from domains.api.endpoints.base import APIError

def require_keys(data: dict, *keys: str) -> dict:
    missing = [k for k in keys if k not in data]
    assert not missing, (
        f"В ответе нет обязательных полей {missing}. Ответ: {data}"
    )
    return data

def expect(data: dict, **expected):
    """Проверяет наличие ключей и их значения. Возвращает data."""
    missing = [k for k in expected if k not in data]
    assert not missing, f"В ответе нет полей {missing}. Ответ: {data}"
    wrong = {k: (expected[k], data[k]) for k in expected if data[k] != expected[k]}
    assert not wrong, f"Неверные значения {{поле: (ожидалось, получено)}} = {wrong}. Ответ: {data}"
    return data

def check_status(response: Response, expected: int = 200) -> Response:
    """
    Проверяет статус и возвращает тот же Response (для чейнинга).
    
    Кидает APIError — удобно в фикстурах и в тестах, где статус — не главное.
    Для явной проверки статуса в тесте используйте assert_status.
    """
    if response.status_code != expected:
        raise APIError(response.status_code, response.text)
    return response


def assert_status(response: Response, expected: int) -> Response:
    """
    Pytest-style проверка статуса — с информативным сообщением.
    
    Используется в тестах, где «должен быть 404» — часть контракта,
    а не неожиданность (тогда был бы check_status + pytest.raises).
    """
    assert response.status_code == expected, (
        f"Ожидался {expected}, получен {response.status_code}. "
        f"Тело: {response.text[:300]!r}"
    )
    return response

def assert_validation_error(response, field: str | None = None, expected_status: int = 422):
    """
    Проверяет, что API вернул ошибку валидации и (опционально)
    указал проблемное поле в теле ответа.
    """
    assert_status(response, expected_status)
    body = get_json(response)
    assert body, f"Ожидалось непустое тело ответа при статусе {expected_status}"

    if field:
        assert field.lower() in str(body).lower(), (
            f"В ответе об ошибке валидации не упоминается поле {field!r}. "
            f"Ответ: {body}"
        )

def get_json(response: Response) -> dict:
    """
    Парсит JSON. Без проверки статуса — это отдельная ответственность.
    
    Если ответ не JSON — кидает APIError с понятным текстом,
    а не голый JSONDecodeError.
    """
    if not response.content:
        return {}
    try:
        return response.json()
    except ValueError:
        raise APIError(
            response.status_code,
            f"Ожидался JSON, получено: {response.text[:300]!r}",
        ) from None


def get_text(response: Response) -> str:
    """Возвращает тело как текст (для HTML, XML, plain)."""
    return response.text