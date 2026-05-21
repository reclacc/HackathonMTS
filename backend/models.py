"""
Модуль содержит SQLAlchemy-модели (описание таблиц базы данных).
"""

from sqlalchemy import Column, BigInteger, Integer, String, Text, JSON, ForeignKey, Boolean
from sqlalchemy.orm import relationship
from database import Base

class UserModel(Base):
    """
    Таблица пользователей и их сохранённых профилей.
    """
    __tablename__ = "users"

    # В качестве id используется telegram_id, пришедший от бота
    telegram_id = Column(BigInteger, primary_key=True, index=True)
    goal = Column(String, nullable=False)
    sphere = Column(String, nullable=False)
    current_level = Column(String, nullable=False)
    skills = Column(String, nullable=True)
    preferred_format = Column(String, nullable=True)
    hours_per_week = Column(Integer, nullable=True)
    motivation = Column(String, nullable=True)

    # Связь с таблицей треков (у юзера может быть сгенерирован трек)
    tracks = relationship("TrackModel", back_populates="user")


class MaterialModel(Base):
    """
    База образовательных материалов, по которой ИИ будет искать курсы (RAG).
    """
    __tablename__ = "materials"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    title = Column(String, nullable=False)
    url = Column(String, nullable=False)
    source = Column(String, nullable=False, index=True)     # например: "Stepik", "YouTube"
    duration = Column(String, nullable=True)                # например: "2 часа", "45 минут"
    description = Column(String, nullable=True)
    
    # Теги для фильтрации
    sphere = Column(String, nullable=False, index=True)     # например: "Программирование"
    difficulty = Column(String, nullable=False, index=True) # например: "beginner"


class TrackModel(Base):
    """
    Таблица сгенерированных образовательных маршрутов.
    """
    __tablename__ = "tracks"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    user_id = Column(BigInteger, ForeignKey("users.telegram_id"), nullable=False)
    current_step = Column(Integer, default=1, nullable=False)
    is_active = Column(Boolean, default=True)
    
    # Весь сложный JSON от ИИ в одну колонку
    full_track_json = Column(JSON, nullable=False)

    # Обратная связь для связи с моделью User
    user = relationship("UserModel", back_populates="tracks")


class SphereFeedbackModel(Base):
    """
    Запросы пользователей на новые сферы (например, ввели своё в «Другое»).
    """
    __tablename__ = "sphere_feedback"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    user_id = Column(BigInteger, nullable=False, index=True)
    sphere = Column(String, nullable=False)
    goal = Column(String, nullable=True)
    comment = Column(Text, nullable=True)
