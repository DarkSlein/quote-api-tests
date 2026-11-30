import uuid
import pytest

def assert_uuid(value, field: str = "id"):
    """Проверяет, что значение — непустая строка в формате UUID."""
    assert isinstance(value, str) and value, (
        f"{field} должен быть непустой строкой, получено: {value!r}"
    )
    try:
        uuid.UUID(value)
    except ValueError:
        pytest.fail(f"{field} не валидный UUID: {value!r}")