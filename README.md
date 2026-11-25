### **Запуск тестов:**
```bash
# Копируем .env.example
cp .env.example .env

# Редактируем .env под своё окружение
nano .env

# Запускаем тесты
pytest tests/ -v

# Запускаем smoke-тесты
pytest tests/ -v -m "smoke"

# Запускаем с покрытием
pytest tests/ --cov=domains --cov-report=html

# Запускаем только тесты DELETE
pytest tests/test_quotes_api.py::TestQuotesAPI::test_delete_quote -v
```