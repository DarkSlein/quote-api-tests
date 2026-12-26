import json
import logging
import uuid
import pytest

from utils.assertions import assert_uuid
from utils.helpers import assert_status, assert_validation_error, expect, get_json

logger = logging.getLogger(__name__)

class TestQuoteGet:
    def test_get_quote_by_id_full_body_gt_01(
        self, api_client, created_quote, db_repository
    ):
        """GT-01: Взятие цитаты с полной информацией"""
        # Arrange
        quote_id, payload = created_quote

        # Act
        response = api_client.quotes.get_by_id(quote_id)

        # Assert
        assert_status(response, 200)
        data = get_json(response)

        assert_uuid(data.get("id"), "id")
        assert data.get("id") == quote_id, (
            f"id в ответе не совпадает с запрошенным: "
            f"ожидали {quote_id!r}, получили {data.get('id')!r}. Ответ: {data}"
        )

        # Проверяем, что все переданные поля сохранились без изменений
        expect(
            data,
            text=payload["text"],
            author=payload["author"],
            source=payload["source"],
            language=payload["language"],
            category=payload["category"],
            era=payload["era"],
        )

        # Непереданный rating должен остаться дефолтным значением 0
        assert data.get("rating") == 0, (
            f"Ожидался дефолтный rating=0, получено {data.get('rating')!r}. Ответ: {data}"
        )

        # Проверяем, что в БД по-прежнему ровно одна запись с таким текстом
        count = db_repository.count_quotes_by_text(payload["text"])
        assert count == 1, (
            f"В БД найдено {count} записей с text={payload['text']!r} "
            f"после GET по ID (должно быть 1)"
        )

    def test_get_quote_by_id_not_found_gt_02(
        self, api_client, db_cleanup
    ):
        """GT-02: Валидный UUID, которого нет в БД."""
        # Arrange: генерируем UUID и убеждаемся, что его точно нет в БД
        missing_id = str(uuid.uuid4())
        db_cleanup.quote_id(missing_id)

        # Act
        response = api_client.quotes.get_by_id(missing_id)

        # Assert
        assert_status(response, 404)
        body = get_json(response)
        assert body.get("detail"), (
            f"Ожидалось непустое поле 'detail' в ответе: {body}"
        )

    @pytest.mark.parametrize(
        "invalid_id",
        [
            pytest.param("123", id="numeric"),
            pytest.param("not-a-uuid", id="non-uuid-string"),
        ],
    )
    def test_get_quote_by_id_invalid_uuid_gt_03(
        self, api_client, invalid_id
    ):
        """GT-03: Невалидный UUID в path — 422."""
        # Act
        response = api_client.quotes.get_by_id(invalid_id)

        # Assert
        assert_validation_error(response)

    def test_get_quote_by_id_repeated_reads_gt_04(
        self, api_client, created_quote, db_repository
    ):
        """GT-04: Повторный GET после создания — данные стабильны, rating не меняется."""
        # Arrange
        quote_id, payload = created_quote

        # Act: два последовательных GET
        resp_1 = api_client.quotes.get_by_id(quote_id)
        assert_status(resp_1, 200)
        data_1 = get_json(resp_1)

        resp_2 = api_client.quotes.get_by_id(quote_id)
        assert_status(resp_2, 200)
        data_2 = get_json(resp_2)

        # Assert: оба ответа идентичны по всем полям и rating
        assert data_1 == data_2, (
            f"Повторный GET вернул другие данные:\n"
            f"первый:  {data_1}\n"
            f"второй:  {data_2}"
        )

        # rating после серии чтений остаётся дефолтным (GET не мутирует)
        assert data_2.get("rating") == 0, (
            f"rating изменился после повторного GET: {data_2.get('rating')!r}. "
            f"Ответ: {data_2}"
        )
        expect(
            data_2,
            text=payload["text"],
            author=payload["author"],
            language=payload["language"],
            rating=0,
        )

        # В БД по-прежнему одна запись с этим текстом
        count = db_repository.count_quotes_by_text(payload["text"])
        assert count == 1, (
            f"В БД найдено {count} записей с text={payload['text']!r} "
            f"после двух GET (должно быть 1)"
        )

    def test_get_quote_by_id_after_deletion_gt_05(
        self, api_client, created_quote, db_repository
    ):
        """GT-05: GET после создания и удаления — 404."""
        # Arrange
        quote_id, payload = created_quote

        delete_resp = api_client.quotes.delete(quote_id)
        assert_status(delete_resp, 204)

        # Проверяем, что запись действительно исчезла из БД
        count = db_repository.count_quotes_by_text(payload["text"])
        assert count == 0, (
            f"В БД осталось {count} записей с text={payload['text']!r} "
            f"после DELETE (должно быть 0)"
        )

        # Act
        response = api_client.quotes.get_by_id(quote_id)

        # Assert
        assert_status(response, 404)
        body = get_json(response)
        assert body.get("detail"), (
            f"Ожидалось непустое поле 'detail' в ответе: {body}"
        )

    def test_get_quote_by_id_after_rate_gt_06(
        self, api_client, created_quote, db_repository
    ):
        """GT-06: GET после rate — rating изменился, остальные поля стабильны."""
        quote_id, payload = created_quote

        rate_resp = api_client.quotes.rate(quote_id, action="increment")
        assert_status(rate_resp, 200)

        # Act
        get_resp = api_client.quotes.get_by_id(quote_id)
        assert_status(get_resp, 200)
        data = get_json(get_resp)

        # Assert

        assert data.get("rating") == 1, (
            f"Ожидался rating=1 после increment, получено {data.get('rating')!r}. "
            f"Ответ: {data}"
        )

        # Остальные поля не изменились
        expect(
            data,
            text=payload["text"],
            author=payload["author"],
            language=payload["language"],
            category=payload["category"],
            era=payload["era"],
            source=payload["source"],
        )

        # В БД по-прежнему одна запись (rate не создаёт дубликатов)
        count = db_repository.count_quotes_by_text(payload["text"])
        assert count == 1, (
            f"В БД найдено {count} записей с text={payload['text']!r} "
            f"после rate (должно быть 1)"
        )