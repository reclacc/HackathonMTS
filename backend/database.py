"""
Модуль для настройки подключения к базе данных PostgreSQL.
Безопасно загружает конфигурацию из переменных окружения.
"""

import os
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise ValueError(
        "Критическая ошибка: Переменная окружения DATABASE_URL не задана! "
        "Проверьте наличие и заполнение файла .env"
    )

# Создаем движок подключения
engine = create_engine(DATABASE_URL)

# Фабрика сессий
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Базовый класс для моделей
Base = declarative_base()

def get_db():
    """
    Dependency для FastAPI для управления сессиями БД.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
