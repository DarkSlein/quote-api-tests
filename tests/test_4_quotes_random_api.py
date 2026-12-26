import logging
import pytest

from utils.assertions import assert_uuid
from utils.helpers import assert_status, assert_validation_error, expect, get_json

logger = logging.getLogger(__name__)


class TestQuoteRandom:
    def test_get_random_quote_no_params_rn_01(self, api_client, created_quote):
        """RN-01: Получение случайной цитаты"""
        # Arrange
        quote_id, payload = created_quote

        # Act
        response = api_client.quotes.get_random()

        # Assert
        assert_status(response, 200)
        data = get_json(response)

        assert isinstance(data, list), (
            f"Ожидался JSON-массив, получено {type(data).__name__}: {data!r}"
        )
        assert len(data) == 1, (
            f"Ожидался массив длины 1, получено {len(data)}: {data!r}"
        )

        quote = data[0]
        assert isinstance(quote, dict), (
            f"Элемент массива должен быть объектом, получено "
            f"{type(quote).__name__}: {quote!r}"
        )

        assert_uuid(quote.get("id"), "id")
        assert quote["id"] == quote_id, (
            f"Random вернул чужую цитату id={quote['id']!r}, "
            f"ожидали созданную нами {quote_id!r}. "
            f"В БД остались цитаты от других тестов."
        )
        assert quote.get("text"), f"text должен быть непустым: {quote!r}"
        expect(quote, language="ru", rating=0)

    @pytest.mark.parametrize(
        "create_count, limit, expected_count",
        [
            pytest.param(0, 3, 0, id="0-limit-3"),
            pytest.param(3, 3, 3, id="3-limit-3"),
            pytest.param(0, None, 0, id="0-created-no-limit"),
            pytest.param(3, None, 1, id="3-created-no-limit"),
        ],
    )
    def test_get_random_quotes_limit_rn_02(
        self, api_client, create_quote, create_count, limit, expected_count
    ):
        """RN-02: Проверка цитат с limit."""
        # Arrange
        for _ in range(create_count):
            create_quote()

        # Act
        params = {"limit": limit} if limit is not None else None
        response = api_client.quotes.get_random(params=params)

        # Assert
        assert_status(response, 200)
        data = get_json(response)

        assert isinstance(data, list), (
            f"Ожидался JSON-массив, получено {type(data).__name__}: {data!r}"
        )
        assert len(data) == expected_count, (
            f"Ожидалось {expected_count} цитат, получено {len(data)}: {data!r}"
        )

        for quote in data:
            assert_uuid(quote.get("id"), "id")

    @pytest.mark.parametrize(
        "limit",
        [
            pytest.param(0, id="zero"),
            pytest.param(11, id="above-max"),
        ],
    )
    def test_get_random_quotes_invalid_limit_rn_03(
        self, api_client, limit
    ):
        """RN-03: limit вне допустимого диапазона (0, 11) — 422."""
        # Act
        response = api_client.quotes.get_random(params={"limit": limit})

        # Assert
        assert_validation_error(response, field="limit")

    def test_get_random_quote_with_min_rating_rn_04(
        self, api_client, create_quote
    ):
        """RN-04: min_rating фильтрует цитаты — возвращается только подходящая."""
        # Arrange: две цитаты с разным рейтингом
        quote_low, _ = create_quote()      # rating=0 по умолчанию
        quote_high, _ = create_quote()

        # Поднимаем рейтинг второй цитаты до 2
        for _ in range(2):
            rate_resp = api_client.quotes.rate(quote_high["id"], action="increment")
            assert_status(rate_resp, 200)

        # Act: min_rating=1 должен отфильтровать низкую цитату
        response = api_client.quotes.get_random(params={"min_rating": 1})

        # Assert
        assert_status(response, 200)
        data = get_json(response)

        assert isinstance(data, list), (
            f"Ожидался JSON-массив, получено {type(data).__name__}: {data!r}"
        )
        assert len(data) == 1, (
            f"Ожидалась ровно одна цитата (rating>=1), получено {len(data)}: {data!r}"
        )

        quote = data[0]
        assert_uuid(quote.get("id"), "id")
        assert quote["id"] == quote_high["id"], (
            f"Random вернул цитату с rating={quote.get('rating')!r} "
            f"(id={quote['id']!r}), ожидали high id={quote_high['id']!r}. "
            f"Фильтр min_rating не сработал."
        )
        assert quote.get("rating", 0) >= 1, (
            f"Возвращённая цитата имеет rating={quote.get('rating')!r} < min_rating=1"
        )

    def test_get_random_quote_negative_min_rating_rn_05(
        self, api_client
    ):
        """RN-05: min_rating=-1 — 422 (нарушение ge=0)."""
        # Act
        response = api_client.quotes.get_random(params={"min_rating": -1})

        # Assert
        assert_validation_error(response, field="min_rating")

    def test_get_random_quote_repeated_calls_rn_06(
        self, api_client, create_quote
    ):
        """RN-06: Несколько вызовов подряд — состав может меняться (ORDER BY random())."""
        # Arrange: 5 цитат, чтобы выборка была осмысленной
        our_ids = set()
        for _ in range(5):
            data, _ = create_quote()
            our_ids.add(data["id"])

        calls = 20
        seen_ids = []

        # Act + Assert на каждом вызове
        for i in range(calls):
            response = api_client.quotes.get_random(params={"limit": 1})
            assert_status(response, 200)
            data = get_json(response)

            assert isinstance(data, list) and len(data) == 1, (
                f"Вызов #{i}: ожидался массив длины 1, получено {data!r}"
            )

            quote = data[0]
            assert_uuid(quote.get("id"), "id")
            assert quote["id"] in our_ids, (
                f"Вызов #{i}: random вернул чужую цитату id={quote['id']!r}, "
                f"наши: {our_ids}"
            )
            seen_ids.append(quote["id"])

        # Санити-чек: 20 вызовов при 5 цитатах дали бы одну и ту же
        # цитату с вероятностью (1/5)^19 — практически невозможное событие.
        # Падение = random не рандомит.
        distinct = set(seen_ids)
        assert len(distinct) >= 2, (
            f"За {calls} вызовов random вернул только одну цитату "
            f"id={next(iter(distinct))!r}. ORDER BY random() не работает?"
        )

    @pytest.mark.parametrize(
        "filter_field, filter_value, other_value",
        [
            pytest.param(
                "category", "категория-А-RN07", "категория-Б-RN07", id="category"
            ),
            pytest.param("era", "Эра-А-RN07", "Эра-Б-RN07", id="era"),
        ],
    )
    def test_get_random_quote_filter_by_category_or_era_rn_07(
        self, api_client, create_quote, filter_field, filter_value, other_value
    ):
        """RN-07: Фильтр по category/era — возвращаются только подходящие цитаты."""
        # Arrange: одна подходящая, одна заведомо не подходящая
        matching, _ = create_quote(**{filter_field: filter_value})
        create_quote(**{filter_field: other_value})

        # Act
        response = api_client.quotes.get_random(
            params={filter_field: filter_value}
        )

        # Assert
        assert_status(response, 200)
        data = get_json(response)

        assert isinstance(data, list), (
            f"Ожидался JSON-массив, получено {type(data).__name__}: {data!r}"
        )
        assert len(data) == 1, (
            f"Ожидалась ровно одна цитата с {filter_field}={filter_value!r}, "
            f"получено {len(data)}: {data!r}"
        )

        quote = data[0]
        assert_uuid(quote.get("id"), "id")
        assert quote["id"] == matching["id"], (
            f"Random вернул id={quote['id']!r} с {filter_field}={quote.get(filter_field)!r}, "
            f"ожидали id={matching['id']!r} с {filter_field}={filter_value!r}. "
            f"Фильтр {filter_field} не сработал."
        )
        assert quote.get(filter_field) == filter_value, (
            f"Поле {filter_field!r} в ответе = {quote.get(filter_field)!r}, "
            f"ожидали {filter_value!r}"
        )

    def test_get_random_quote_combined_category_and_era_rn_08(
        self, api_client, create_quote
    ):
        """RN-08: Фильтр по category И era одновременно."""
        # Arrange: 4 цитаты — все комбинации
        cat_a = "cat-RN08-A"
        cat_b = "cat-RN08-B"
        era_a = "era-RN08-A"
        era_b = "era-RN08-B"

        expected, _ = create_quote(category=cat_a, era=era_a)
        create_quote(category=cat_a, era=era_b)
        create_quote(category=cat_b, era=era_a)
        create_quote(category=cat_b, era=era_b)

        # Act
        response = api_client.quotes.get_random(
            params={"category": cat_a, "era": era_a}
        )

        # Assert: под оба фильтра подходит ровно одна цитата
        assert_status(response, 200)
        data = get_json(response)

        assert len(data) == 1, f"Ожидалась одна цитата, получено {len(data)}: {data!r}"
        assert data[0]["id"] == expected["id"], (
            f"Ожидали id={expected['id']!r}, получили {data[0]['id']!r}. "
            f"Комбинированный фильтр не сработал."
        )

    @pytest.mark.parametrize(
        "params",
        [
            pytest.param({"category": "несуществующая-RN09"}, id="unknown-category"),
            pytest.param({"era": "Несуществующая эра RN09"}, id="unknown-era"),
        ],
    )
    def test_get_random_quote_filter_no_match_rn_09(
        self, api_client, create_quote, params
    ):
        """RN-09: Несуществующий фильтр — пустой массив."""
        create_quote()  # БД непуста

        response = api_client.quotes.get_random(params=params)

        assert_status(response, 200)
        data = get_json(response)
        assert data == [], f"Ожидался пустой массив, получено: {data!r}"

# ID	Сценарий	Ожидание

#RN-01
#без параметров
#200, массив длины 1

#RN-02
#limit=3
#длина ≤ 3 (меньше, если в БД меньше записей)

#RN-03
#limit=10
#ок; limit=11 / limit=0 → 422

#RN-04
#min_rating=0 vs большое число вроде 999999
#второе — [], не 404

#RN-05
#min_rating=-1
#422 (ge=0)

#RN-06
#несколько вызовов подряд
#состав может меняться (ORDER BY random())

#RN-07
#category / era
#пусто, если связи не заполнены