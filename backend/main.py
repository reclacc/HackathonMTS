"""
Главный модуль backend приложения.
Инициализирует FastAPI сервер и описывает эндпоинты для работы с фронтендом/ботом.
"""

from fastapi import FastAPI
from schemas import UserProfileRequest, TrackResponse, StepFeedbackRequest, FeedbackResponse
import models
from database import engine

# Автоматически создаются таблицы в PostgreSQL при запуске приложения
models.Base.metadata.create_all(bind=engine)

# Инициализация приложения FastAPI с метаданными для swagger документации
app = FastAPI(
    title="Progressors AI API",
    description="API для генерации и управления персональными образовательными маршрутами.",
    version="1.0.0"
)

@app.post(
    "/api/v1/profile", 
    response_model=TrackResponse,
    summary="Создать профиль и получить маршрут",
    tags=["Образовательный маршрут"]
)
async def create_profile_and_generate_track(profile: UserProfileRequest):
    """
    Принимает данные опроса пользователя, сохраняет профиль в БД 
    и инициирует генерацию образовательного трека через AI-модуль.
    
    Временно возвращает заглушку (mock-data) для настройки клиента.
    """
    # TODO: Реализовать сохранение profile в БД
    # TODO: Реализовать запрос к RAG-системе для получения списка материалов
    # TODO: Вызвать функцию генерации у AI-модуля
    
    return {
        "track_title": "Заглушка: Маршрут генерируется",
        "track_description": "Данные успешно получены сервером. В разработке...",
        "steps": []
    }


@app.post(
    "/api/v1/feedback", 
    response_model=FeedbackResponse,
    summary="Отправить обратную связь по шагу",
    tags=["Обратная связь"]
)
async def send_feedback(feedback: StepFeedbackRequest):
    """
    Обрабатывает нажатие кнопок ('Сложно', 'Просто', 'Пройдено') под материалом.
    При необходимости запускает перегенерацию маршрута.
    """
    # TODO: Найти пользователя и текущий маршрут в БД
    # TODO: Если feedback.action == 'too_hard', инициировать перестройку маршрута через AI
    
    return {
        "status": "success",
        "message": f"Получен фидбек '{feedback.action}' на шаг {feedback.step_number}",
        "is_track_updated": False,
        "new_track": None
    }
