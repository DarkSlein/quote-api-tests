import pytest

class TestQuotesAPI:
    """Тесты для Quotes API с новой архитектурой"""
    
    def test_get_all_quotes(self, api_client, db_repository):
        """Тест получения всех цитат"""
        # Act
        result = api_client['quotes'].get_all()
        
        # Assert
        assert isinstance(result, list)
        
        # Проверяем, что данные совпадают с БД
        db_quotes = db_repository.get_all_with_authors()
        assert len(result) == len(db_quotes)
    
    def test_create_and_get_quote(self, api_client, db_repository, sample_quote_data):
        """Тест создания и получения цитаты"""
        # Act - создаём цитату через API
        created_quote = api_client['quotes'].create(sample_quote_data)
        
        # Assert - проверяем ответ API
        assert created_quote["text"] == sample_quote_data["text"]
        assert created_quote["author_name"] == sample_quote_data["author_name"]
        
        # Act - получаем через API
        retrieved_quote = api_client['quotes'].get_by_id(created_quote["id"])
        
        # Assert - проверяем, что данные совпадают
        assert retrieved_quote["text"] == sample_quote_data["text"]
        
        # Проверяем в БД
        db_quote = db_repository.get_with_authors(created_quote["id"])
        assert db_quote is not None
        assert db_quote.text == sample_quote_data["text"]
    
    def test_delete_quote(self, api_client, db_repository, sample_quote_data):
        """Тест удаления цитаты"""
        # Arrange - создаём цитату
        created_quote = api_client['quotes'].create(sample_quote_data)
        quote_id = created_quote["id"]
        
        # Act - удаляем через API
        delete_result = api_client['quotes'].delete(quote_id)
        
        # Assert - проверяем ответ
        assert delete_result["message"] == "Цитата успешно удалена"
        assert delete_result["deleted_id"] == quote_id
        
        # Проверяем, что цитаты нет в БД
        db_quote = db_repository.get_by_id(quote_id)
        assert db_quote is None
        
        # Проверяем, что GET возвращает 404
        with pytest.raises(ValueError) as exc_info:
            api_client['quotes'].get_by_id(quote_id)
        assert "404" in str(exc_info.value)
    
    def test_update_quote(self, api_client, db_repository, sample_quote_data):
        """Тест обновления цитаты"""
        # Arrange - создаём цитату
        created_quote = api_client['quotes'].create(sample_quote_data)
        quote_id = created_quote["id"]
        
        # Act - обновляем
        update_data = {"text": "Обновлённый текст", "rating": 10}
        updated_quote = api_client['quotes'].update(quote_id, update_data)
        
        # Assert
        assert updated_quote["text"] == update_data["text"]
        assert updated_quote["rating"] == update_data["rating"]
        
        # Проверяем в БД
        db_quote = db_repository.get_by_id(quote_id)
        assert db_quote.text == update_data["text"]
    
    def test_rate_quote(self, api_client, db_repository, sample_quote_data):
        """Тест оценки цитаты"""
        # Arrange
        created_quote = api_client['quotes'].create(sample_quote_data)
        quote_id = created_quote["id"]
        
        # Act - увеличиваем рейтинг
        rated_quote = api_client['quotes'].rate(quote_id, "increment")
        
        # Assert
        assert "rating" in rated_quote
        assert rated_quote["rating"] == sample_quote_data["rating"] + 1
    
    def test_get_random_quote_with_filter(self, api_client, db_repository):
        """Тест получения случайной цитаты с фильтрацией"""
        # Act
        random_quote = api_client['quotes'].get_random({"category": "тестирование"})
        
        # Assert
        assert "id" in random_quote
        assert "text" in random_quote
        assert random_quote["category"] == "тестирование"

class TestQuotesAPIEdgeCases:
    """Тесты граничных случаев"""
    
    def test_delete_nonexistent_quote(self, api_client):
        """Тест удаления несуществующей цитаты"""
        with pytest.raises(ValueError) as exc_info:
            api_client['quotes'].delete(99999)
        assert "404" in str(exc_info.value)
    
    def test_create_quote_invalid_data(self, api_client):
        """Тест создания цитаты с некорректными данными"""
        invalid_data = {"text": ""}  # Пустой текст
        
        with pytest.raises(ValueError) as exc_info:
            api_client['quotes'].create(invalid_data)
        assert "400" in str(exc_info.value)
    
    def test_concurrent_operations(self, api_client, db_repository, sample_quote_data):
        """Тест конкурентных операций"""
        import concurrent.futures
        
        # Создаём несколько цитат параллельно
        with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
            futures = [
                executor.submit(api_client['quotes'].create, sample_quote_data)
                for _ in range(5)
            ]
            
            results = [f.result() for f in futures]
        
        # Проверяем, что все создались
        assert len(results) == 5
        for result in results:
            assert "id" in result
        
        # Проверяем в БД
        db_quotes = db_repository.get_all()
        assert len(db_quotes) >= 5