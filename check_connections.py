import sys
import os
from pathlib import Path

project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from config.settings import settings
import psycopg2
import httpx

def check_db():
    try:
        conn = psycopg2.connect(
            host=settings.db_host,
            port=settings.db_port,
            dbname=settings.db_name,
            user=settings.db_user,
            password=settings.db_password,
            connect_timeout=5
        )
        print("✅ Подключение к базе данных успешно")
        conn.close()
    except Exception as e:
        print(f"❌ Ошибка подключения к базе данных: {e}")

def check_api():
    try:
        response = httpx.get(settings.api_base_url, timeout=15.0)
        print(f"✅ Подключение к API успешно, статус: {response.status_code}")
    except Exception as e:
        print(f"❌ Ошибка подключения к API: {e}")

if __name__ == "__main__":
    print("DB Host:", settings.db_host)
    print("API Url:", settings.api_base_url)
    check_db()
    check_api()