import pytest

from domains.api.endpoints.base import APIError


class TestQuotesAPI:
    """Тесты для Quotes API с новой архитектурой"""

    def test_get_all_quotes(self, api_client, db_repository):
        """Тест получения всех цитат"""
        result = api_client["quotes"].get_all()

        assert isinstance(result, list)

        db_quotes = db_repository.get_all_with_authors()
        assert len(result) == len(db_quotes)

    def test_create_and_get_quote(self, api_client, db_repository, sample_quote_data):
        """Цитата и автор появляются в БД после создания через API."""
        created_quote = api_client["quotes"].create(sample_quote_data)

        assert created_quote["text"] == sample_quote_data["text"]
        assert created_quote["author"] == sample_quote_data["author"]

        retrieved_quote = api_client["quotes"].get_by_id(created_quote["id"])
        assert retrieved_quote["text"] == sample_quote_data["text"]

        db_quote = db_repository.get_with_authors(created_quote["id"])
        assert db_quote is not None
        assert db_quote.text == sample_quote_data["text"]
        assert db_quote.author_name == sample_quote_data["author"]

        author = db_repository.get_author_by_name(sample_quote_data["author"])
        assert author is not None
        assert author.name == sample_quote_data["author"]
        assert str(db_quote.author_id) == str(author.id)

    def test_delete_quote(self, api_client, db_repository, sample_quote_data):
        """Тест удаления цитаты"""
        created_quote = api_client["quotes"].create(sample_quote_data)
        quote_id = created_quote["id"]

        delete_result = api_client["quotes"].delete(quote_id)

        assert delete_result["message"] == "Цитата успешно удалена"
        assert delete_result["deleted_id"] == quote_id

        db_quote = db_repository.get_by_id(quote_id)
        assert db_quote is None

        with pytest.raises(APIError) as exc_info:
            api_client["quotes"].get_by_id(quote_id)
        assert exc_info.value.status_code == 404

    def test_update_quote(self, api_client, db_repository, sample_quote_data):
        """Тест обновления цитаты"""
        created_quote = api_client["quotes"].create(sample_quote_data)
        quote_id = created_quote["id"]

        update_data = {"text": "Обновлённый текст", "rating": 10}
        updated_quote = api_client["quotes"].update(quote_id, update_data)

        assert updated_quote["text"] == update_data["text"]
        assert updated_quote["rating"] == update_data["rating"]

        db_quote = db_repository.get_by_id(quote_id)
        assert db_quote.text == update_data["text"]

    def test_rate_quote(self, api_client, db_repository, sample_quote_data):
        """Тест оценки цитаты"""
        created_quote = api_client["quotes"].create(sample_quote_data)
        quote_id = created_quote["id"]

        rated_quote = api_client["quotes"].rate(quote_id, "increment")

        assert "rating" in rated_quote
        assert rated_quote["rating"] == sample_quote_data["rating"] + 1

    def test_get_random_quote_with_filter(self, api_client, db_repository, sample_quote_data):
        """Тест получения случайной цитаты с фильтрацией"""
        api_client["quotes"].create(sample_quote_data)

        random_quote = api_client["quotes"].get_random({"category": sample_quote_data["category"]})

        assert "id" in random_quote
        assert "text" in random_quote
        assert random_quote["category"] == sample_quote_data["category"]


class TestQuotesAPIEdgeCases:
    """Тесты граничных случаев"""

    def test_delete_nonexistent_quote(self, api_client):
        """Тест удаления несуществующей цитаты"""
        with pytest.raises(ValueError) as exc_info:
            api_client["quotes"].delete("00000000-0000-0000-0000-000000000000")
        assert exc_info.value.status_code == 404

    def test_create_quote_invalid_data(self, api_client):
        """Тест создания цитаты с некорректными данными"""
        invalid_data = {"text": ""}

        with pytest.raises(ValueError) as exc_info:
            api_client["quotes"].create(invalid_data)
        assert exc_info.value.status_code == 400

    def test_concurrent_operations(self, api_client, db_repository, sample_quote_data):
        """Тест конкурентных операций"""
        import concurrent.futures

        with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
            futures = [
                executor.submit(api_client["quotes"].create, sample_quote_data)
                for _ in range(5)
            ]
            results = [f.result() for f in futures]

        assert len(results) == 5
        for result in results:
            assert "id" in result
            db_quote = db_repository.get_by_id(result["id"])
            assert db_quote is not None
            assert db_quote.text == sample_quote_data["text"]

        author = db_repository.get_author_by_name(sample_quote_data["author"])
        assert author is not None
