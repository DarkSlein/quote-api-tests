import json
import logging
import uuid
import pytest

from utils.assertions import assert_uuid
from utils.helpers import assert_status, assert_validation_error, expect, get_json

logger = logging.getLogger(__name__)

def _preview(text: str, n: int = 60) -> str:
    """Короткое представление длинного текста для assertion-сообщений.

    Без него при провале теста на text=2000 символов в CI будет
    вывалено 4000 символов — читать невозможно.
    """
    if len(text) <= n:
        return repr(text)
    return f"{text[:n]!r}... (всего {len(text)} символов)"

class TestQuoteCreate:
    def test_create_quote_minimal_cr_01(self, api_client, db_repository, db_cleanup):
        """CR-01: Создание минимальной цитаты только с полем text."""
        # Arrange
        text = "Тестовая цитата раз два"
        db_cleanup.quote_by_text(text)

        # Act
        response = api_client.quotes.create({"text": text})

        # Assert
        assert_status(response, 201)
        data = get_json(response)

        created_id = data.get("id")
        if created_id:
            db_cleanup.quote_id(created_id)

        assert_uuid(created_id, "id")
        expect(data, author=None, language="ru", rating=0)

        assert data.get("text") == text, (
            f"text должен вернуться без изменений, "
            f"получено: {data.get('text')!r}. Ответ: {data}"
        )

        count = db_repository.count_quotes_by_text(text)
        assert count == 1, f"В БД найдено {count} записей с text={text!r} после 201 (должно быть 1)"

    def test_create_quote_full_body_cr_02(
        self, api_client, sample_quote_data, db_repository, db_cleanup
    ):
        """CR-02: Создание цитаты со всеми полями и проверка значений по умолчанию."""
        # Arrange
        payload = sample_quote_data
        db_cleanup.author(payload["author"])
        db_cleanup.category(payload["category"])
        db_cleanup.era(payload["era"])
        db_cleanup.quote_by_text(payload["text"])

        # Act
        response = api_client.quotes.create(payload)

        # Assert
        assert_status(response, 201)
        data = get_json(response)

        created_id = data.get("id")
        if created_id:
            db_cleanup.quote_id(created_id)

        assert_uuid(created_id, "id")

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

        # Непереданный rating должен получить дефолтное значение 0
        assert data.get("rating") == 0, (
            f"Ожидался дефолтный rating=0, получено {data.get('rating')!r}. Ответ: {data}"
        )

        count = db_repository.count_quotes_by_text(payload["text"])
        assert count == 1, f"В БД найдено {count} записей с text={payload['text']!r} после 201 (должно быть 1)"

    def test_create_quote_existing_author_category_and_era_cr_03(
        self, api_client, db_repository, sample_quote_data, db_cleanup
    ):
        """CR-03: Создание двух цитат с одним автором, категорией, эрой и разным текстом."""
        # Arrange
        author = sample_quote_data["author"]
        db_cleanup.author(author)
        db_cleanup.category(sample_quote_data["category"])
        db_cleanup.era(sample_quote_data["era"])

        payload_1 = {**sample_quote_data, "text": f"Первая цитата {author}"}
        payload_2 = {**sample_quote_data, "text": f"Вторая цитата {author}"}
        db_cleanup.quote_by_text(payload_1["text"])
        db_cleanup.quote_by_text(payload_2["text"])

        # Act
        resp_1 = api_client.quotes.create(payload_1)
        resp_2 = api_client.quotes.create(payload_2)

        # Assert
        assert_status(resp_1, 201)
        assert_status(resp_2, 201)

        data_1 = get_json(resp_1)
        data_2 = get_json(resp_2)

        id_1, id_2 = data_1.get("id"), data_2.get("id")
        assert_uuid(id_1, "id (первый POST)")
        assert_uuid(id_2, "id (второй POST)")
        assert id_1 != id_2, f"id цитат совпадают ({id_1!r}) — вторая цитата не создалась"

        expect(data_1, author=author, text=payload_1["text"])
        expect(data_2, author=author, text=payload_2["text"])

        authors_count = db_repository.count_authors_by_name(author)
        assert authors_count == 1, (
            f"Автор {author!r} продублирован в БД: {authors_count} записей вместо 1"
        )

    @pytest.mark.parametrize(
        "second_payload_override",
        [
            pytest.param({}, id="identical-payload"),
            pytest.param({"language": "en"}, id="different-language"),
        ],
    )
    def test_create_quote_duplicate_cr_04(
        self,
        api_client,
        db_repository,
        sample_quote_data,
        db_cleanup,
        second_payload_override,
    ):
        """CR-04: Отказ (409) при создании дубликата по связке (text, author)."""
        # Arrange
        payload_1 = sample_quote_data
        payload_2 = {**payload_1, **second_payload_override}
        db_cleanup.author(payload_1["author"])
        db_cleanup.category(payload_1["category"])
        db_cleanup.era(payload_1["era"])
        db_cleanup.quote_by_text(payload_1["text"])

        # Act
        resp_1 = api_client.quotes.create(payload_1)
        resp_2 = api_client.quotes.create(payload_2)

        # Assert
        assert_status(resp_1, 201)
        created_id = get_json(resp_1).get("id")
        assert_uuid(created_id, "id")

        assert_status(resp_2, 409)
        body = get_json(resp_2)
        assert body.get("detail"), f"Ожидалось непустое поле 'detail' в ответе: {body}"

        # Проверяем, что в БД осталась ровно одна запись и первая цитата не перезаписалась
        count = db_repository.count_quotes_by_text_and_author(
            payload_1["text"], payload_1["author"]
        )
        assert count == 1, f"В БД найдено {count} записей вместо 1"

        get_resp = api_client.quotes.get_by_id(created_id)
        assert_status(get_resp, 200)
        expect(
            get_json(get_resp),
            text=payload_1["text"],
            author=payload_1["author"],
            language=payload_1["language"],
        )

    @pytest.mark.parametrize(
        "second_payload_override",
        [
            pytest.param({}, id="identical-payload"),
            pytest.param({"language": "en"}, id="different-language"),
        ],
    )
    def test_create_quote_duplicate_without_author_cr_05(
        self, api_client, db_repository, db_cleanup, second_payload_override
    ):
        """CR-05: Отказ (409) при создании дубликата по тексту, если author не указан (NULL)."""
        # Arrange
        text = f"Дубликат без автора CR-05 {uuid.uuid4().hex[:8]}"
        db_cleanup.quote_by_text(text)

        payload_1 = {"text": text}
        payload_2 = {**payload_1, **second_payload_override}

        # Act
        resp_1 = api_client.quotes.create(payload_1)
        resp_2 = api_client.quotes.create(payload_2)

        # Assert
        assert_status(resp_1, 201)
        data_1 = get_json(resp_1)
        created_id = data_1.get("id")
        assert_uuid(created_id, "id")
        expect(data_1, author=None)

        assert_status(resp_2, 409)
        body = get_json(resp_2)
        assert body.get("detail"), f"Ожидалось непустое поле 'detail' в ответе: {body}"

        # Проверяем, что SQL NULL-уникальность сработала и в БД ровно 1 запись
        count = db_repository.count_quotes_without_author_by_text(text)
        assert count == 1, f"В БД найдено {count} цитат без автора вместо 1 (text={text!r})"

        # Проверяем, что первая цитата не перезаписалась вторым запросом
        get_resp = api_client.quotes.get_by_id(created_id)
        assert_status(get_resp, 200)
        expect(get_json(get_resp), text=text, author=None, language="ru")

    @pytest.mark.parametrize(
        "use_other_fields",
        [
            pytest.param(False, id="empty-payload"),
            pytest.param(True, id="no-text-with-other-fields"),
        ],
    )
    def test_create_quote_missing_text_cr_06(
        self, api_client, db_repository, sample_quote_data, db_cleanup, use_other_fields
    ):
        """CR-06: Ошибка валидации (422) при отсутствии обязательного поля text."""
        # Arrange
        if use_other_fields:
            payload = sample_quote_data.copy()
            payload.pop("text")
            db_cleanup.author(payload["author"])  # На случай, если сервер всё же создаст автора при 422
            db_cleanup.category(payload["category"])
            db_cleanup.era(payload["era"])
        else:
            payload = {}

        # Act
        response = api_client.quotes.create(payload)

        # Assert
        assert_validation_error(response, field="text")

        # Проверяем, что в БД не просочилась запись с пустым text
        null_count = db_repository.count_quotes_with_null_text()
        assert null_count == 0, f"В БД найдено {null_count} цитат с text IS NULL после 422"

    @pytest.mark.parametrize(
        "text",
        [
            pytest.param("коротко", id="seven-chars"),
            pytest.param("девятьсим", id="nine-chars"),
            pytest.param("аб вг де", id="eight-chars-three-words"),
            pytest.param("", id="empty-string"),
        ],
    )
    def test_create_quote_text_too_short_cr_07(
        self, api_client, db_repository, db_cleanup, text
    ):
        """CR-07: Ошибка валидации (422), если длина text меньше 10 символов."""
        # Arrange
        db_cleanup.quote_by_text(text)

        # Act
        response = api_client.quotes.create({"text": text})

        # Assert
        assert_validation_error(response, field="text")

        count = db_repository.count_quotes_by_text(text)
        assert count == 0, f"В БД найдено {count} записей с коротким text={text!r} после 422"

    @pytest.mark.parametrize(
        "text",
        [
            pytest.param("abcdefghijk", id="one-word-11-chars"),
            pytest.param("abcdefghij klm", id="two-words-14-chars"),
            pytest.param("  abcdefghijklmn  ", id="one-word-padded-spaces"),
        ],
    )
    def test_create_quote_text_too_few_words_cr_08(
        self, api_client, db_repository, db_cleanup, text
    ):
        """CR-08: Доменная ошибка (400), если text >= 10 символов, но содержит < 3 слов."""
        # Arrange
        db_cleanup.quote_by_text(text)
        db_cleanup.quote_by_text(text.strip())

        # Act
        response = api_client.quotes.create({"text": text})

        # Assert
        assert_validation_error(response)

        count = db_repository.count_quotes_by_text(text)
        assert count == 0, f"В БД найдено {count} записей с text={text!r} после 400"

    @pytest.mark.parametrize(
        "build_text",
        [
            pytest.param(lambda s: f"Раз два {s}", id="exact-three-words"),
            pytest.param(lambda s: f"a b {s[:6]}", id="min-length-10-boundary"),
            pytest.param(lambda s: f"Раз два три {s}", id="more-than-three-words"),
        ],
    )
    def test_create_quote_valid_boundaries_cr_09(
        self, api_client, db_cleanup, db_repository, build_text
    ):
        """CR-09: Успешное создание (201) на границах длины (>= 10) и слов (>= 3)."""
        # Arrange
        text = build_text(uuid.uuid4().hex[:8])
        db_cleanup.quote_by_text(text)

        # Act
        response = api_client.quotes.create({"text": text})

        # Assert
        assert_status(response, 201)
        data = get_json(response)

        assert_uuid(data.get("id"), "id")
        expect(
            data,
            text=text,
            author=None,
            language="ru",
            rating=0,
        )

        count = db_repository.count_quotes_by_text(text)
        assert count == 1, f"В БД найдено {count} записей с text={text!r} после 201 (должно быть 1)"

    def test_create_quote_max_length_boundary_cr_10(self, api_client, db_repository, db_cleanup):
        """CR-10: Успешное создание (201) на верхней границе длины text = 2000 символов (UTF-8)."""
        # Arrange: 2000 символов (3 слова), в байтах UTF-8 > 2000 за счёт кириллицы
        prefix = f"альфа бета {uuid.uuid4().hex[:8]}"
        text = prefix + "х" * (2000 - len(prefix))
        db_cleanup.quote_by_text(text)

        # Act
        response = api_client.quotes.create({"text": text})

        # Assert
        assert_status(response, 201)
        data = get_json(response)

        assert_uuid(data.get("id"), "id")
        expect(data, author=None, language="ru", rating=0)

        returned_text = data.get("text", "")
        assert returned_text == text, (
            f"Вернувшийся text (len={len(returned_text)}) не совпал с отправленным "
            f"(len={len(text)}): {_preview(returned_text)} != {_preview(text)}"
        )

        count = db_repository.count_quotes_by_text(text)
        assert count == 1, f"В БД найдено {count} записей с text={text!r} после 201 (должно быть 1)"

    def test_create_quote_max_length_exceeded_cr_11(
        self, api_client, db_repository, db_cleanup
    ):
        """CR-11: Ошибка валидации (422) при превышении верхней границы длины text = 2001 символ."""
        # Arrange: 2001 символ, 3 слова (правило >= 3 слов соблюдено, проверяем только длину)
        prefix = f"альфа бета {uuid.uuid4().hex[:8]}"
        text = prefix + "х" * (2001 - len(prefix))
        db_cleanup.quote_by_text(text)

        # Act
        response = api_client.quotes.create({"text": text})

        # Assert
        assert_validation_error(response, field="text")

        count = db_repository.count_quotes_by_text(text)
        assert count == 0, (
            f"В БД найдено {count} записей с text длиной {len(text)} символов после 422"
        )

    @pytest.mark.parametrize(
        "language",
        [
            pytest.param("RU", id="uppercase"),
            pytest.param("eng", id="three-chars"),
            pytest.param("r", id="one-char"),
        ],
    )
    def test_create_quote_invalid_language_cr_12(
        self, api_client, db_repository, db_cleanup, language
    ):
        """CR-12: Ошибка валидации (422), если language не соответствует ^[a-z]{2}$."""
        # Arrange
        text = f"Валидная цитата для CR-12 {uuid.uuid4().hex[:8]}"
        db_cleanup.quote_by_text(text)

        # Act
        response = api_client.quotes.create({"text": text, "language": language})

        # Assert
        assert_validation_error(response, field="language")

        count = db_repository.count_quotes_by_text(text)
        assert count == 0, f"В БД найдено {count} записей с text={text!r} после 422"

    @pytest.mark.parametrize(
        "language",
        [
            pytest.param("en", id="en"),
            pytest.param("ru", id="ru-control"),
        ],
    )
    def test_create_quote_valid_language_cr_13(self, api_client, db_repository, db_cleanup, language):
        """CR-13: Успешное создание (201) и сохранение переданного language."""
        # Arrange
        text = f"Валидный language CR-13 {uuid.uuid4().hex[:8]}"
        db_cleanup.quote_by_text(text)

        # Act
        response = api_client.quotes.create({"text": text, "language": language})

        # Assert
        assert_status(response, 201)
        data = get_json(response)

        assert_uuid(data.get("id"), "id")
        expect(
            data,
            language=language,
            text=text,
            author=None,
            rating=0,
        )

        count = db_repository.count_quotes_by_text(text)
        assert count == 1, f"В БД найдено {count} записей с text={text!r} после 201 (должно быть 1)"

    @pytest.mark.parametrize(
        "build_request",
        [
            pytest.param(
                lambda _: ("", "application/json", None),
                id="empty-body",
            ),
            pytest.param(
                lambda _: ("{this is not valid JSON", "application/json", None),
                id="malformed-json",
            ),
            pytest.param(
                lambda text: (
                    json.dumps({"text": text}),
                    "text/plain",
                    text,
                ),
                id="wrong-content-type",
            ),
        ],
    )
    def test_create_quote_invalid_body_cr_14(
        self, api_client, db_repository, db_cleanup, build_request
    ):
        """CR-14: Ошибка валидации (422) при пустом теле, невалидном JSON или неверном Content-Type."""
        # Arrange
        unique_text = f"Валидный текст для CR-14 {uuid.uuid4().hex[:8]}"
        body, content_type, text_in_body = build_request(unique_text)
        if text_in_body:
            db_cleanup.quote_by_text(text_in_body)

        # Act
        response = api_client.quotes.create(
            body,
            headers={"Content-Type": content_type},
        )

        # Assert
        assert_validation_error(response)

        if text_in_body:
            count = db_repository.count_quotes_by_text(text_in_body)
            assert count == 0, (
                f"В БД найдено {count} записей при отправке неверного Content-Type={content_type!r}"
            )

    @pytest.mark.parametrize(
        "first_author_suffix, second_author_suffix",
        [
            pytest.param("Автор 1", "Автор 2", id="two-different-authors"),
            pytest.param("Автор 1", None, id="with-author-and-without-author"),
        ],
    )
    def test_create_quote_same_text_different_authors_cr_15(
        self,
        api_client,
        db_repository,
        db_cleanup,
        first_author_suffix,
        second_author_suffix,
    ):
        """CR-15: Успешное создание (201) двух цитат с одинаковым text, но разными авторами."""
        # Arrange
        suffix = uuid.uuid4().hex[:8]
        shared_text = f"Общая известная цитата для CR-15 {suffix}"

        author_1 = f"{first_author_suffix} {suffix}" if first_author_suffix else None
        author_2 = f"{second_author_suffix} {suffix}" if second_author_suffix else None

        db_cleanup.quote_by_text(shared_text)
        if author_1:
            db_cleanup.author(author_1)
        if author_2:
            db_cleanup.author(author_2)

        payload_1 = {"text": shared_text, **({"author": author_1} if author_1 else {})}
        payload_2 = {"text": shared_text, **({"author": author_2} if author_2 else {})}

        # Act
        resp_1 = api_client.quotes.create(payload_1)
        resp_2 = api_client.quotes.create(payload_2)

        # Assert
        assert_status(resp_1, 201)
        assert_status(resp_2, 201)

        data_1 = get_json(resp_1)
        data_2 = get_json(resp_2)

        id_1, id_2 = data_1.get("id"), data_2.get("id")
        assert_uuid(id_1, "id (первый POST)")
        assert_uuid(id_2, "id (второй POST)")
        assert id_1 != id_2, f"id цитат совпадают ({id_1!r}) — вторая цитата не создалась"

        expect(data_1, text=shared_text, author=author_1)
        expect(data_2, text=shared_text, author=author_2)

        count = db_repository.count_quotes_by_text(shared_text)
        assert count == 2, f"В БД найдено {count} цитат с text={shared_text!r} вместо 2"

    @pytest.mark.parametrize(
        "empty_author",
        [
            pytest.param("", id="empty-string"),
            pytest.param("   ", id="whitespace-only"),
        ],
    )
    def test_create_quote_empty_author_normalized_cr_16(
        self, api_client, db_repository, db_cleanup, empty_author
    ):
        """CR-16: Пустой или пробельный author нормализуется в None и не создаёт автора в БД."""
        # Arrange
        text = f"Цитата с нормализацией автора CR-16 {uuid.uuid4().hex[:8]}"
        db_cleanup.quote_by_text(text)
        db_cleanup.author(empty_author)

        # Act
        response = api_client.quotes.create({"text": text, "author": empty_author})

        # Assert
        assert_status(response, 201)
        data = get_json(response)

        assert_uuid(data.get("id"), "id")
        expect(data, text=text, author=None)

        authors_count = db_repository.count_authors_by_name(empty_author)
        assert authors_count == 0, (
            f"В таблице authors создалась запись с пустым именем {empty_author!r}"
        )

    @pytest.mark.parametrize(
        "field, max_len",
        [
            pytest.param("author", 255, id="author-exceeded"),
            pytest.param("category", 100, id="category-exceeded"),
            pytest.param("era", 100, id="era-exceeded"),
            pytest.param("source", 501, id="source-exceeded"),
        ],
    )
    def test_create_quote_optional_fields_max_length_exceeded_cr_17(
        self, api_client, db_repository, db_cleanup, field, max_len
    ):
        """CR-17: Ошибка валидации (422) при превышении max_length у опциональных полей."""
        # Arrange
        text = f"Цитата для проверки max_length ({field}) {uuid.uuid4().hex[:8]}"
        too_long_value = "х" * (max_len + 1)

        db_cleanup.quote_by_text(text)
        if field == "author":
            db_cleanup.author(too_long_value)

        # Act
        response = api_client.quotes.create({"text": text, field: too_long_value})

        # Assert
        assert_validation_error(response, field=field)

        count = db_repository.count_quotes_by_text(text)
        assert count == 0, (
            f"В БД найдено {count} записей при превышении длины поля {field!r}"
        )

    def test_create_quote_after_deletion_cr_18(
        self, api_client, sample_quote_data, db_repository, db_cleanup
    ):
        """CR-18: Успешное повторное создание (201) цитаты с теми же (text, author) после её удаления."""
        # Arrange
        payload = sample_quote_data
        db_cleanup.quote_by_text(payload["text"])
        db_cleanup.author(payload["author"])
        db_cleanup.category(payload["category"])
        db_cleanup.era(payload["era"])
        db_cleanup.quote_by_text(payload["text"])

        # 1. Создаём первую цитату
        resp_create_1 = api_client.quotes.create(payload)
        assert_status(resp_create_1, 201)
        first_id = get_json(resp_create_1).get("id")
        assert_uuid(first_id, "first_id")

        # 2. Удаляем её через штатный API
        resp_delete = api_client.quotes.delete(first_id)
        assert_status(resp_delete, 204)

        # Act: повторно отправляем тот же payload
        resp_create_2 = api_client.quotes.create(payload)

        # Assert
        assert_status(resp_create_2, 201)
        data_2 = get_json(resp_create_2)

        second_id = data_2.get("id")
        assert_uuid(second_id, "second_id")
        assert second_id != first_id, (
            f"Повторно созданная цитата получила старый id={first_id!r}"
        )

        expect(
            data_2,
            text=payload["text"],
            author=payload["author"],
            language=payload["language"],
            rating=0,
        )

        count = db_repository.count_quotes_by_text(payload["text"])
        assert count == 1, f"В БД найдено {count} записей с text={payload['text']!r} после 201 (должно быть 1)"