"""
Pydantic-схемы для валидации данных API.
Определяет контракты взаимодействия между telegram ботом и backend сервером.
"""

from pydantic import BaseModel, Field
from typing import List, Optional
from enum import Enum

class FeedbackAction(str, Enum):
    """
    Перечисление возможных действий пользователя при оценке шага маршрута.
    Используется для строгой типизации кнопок обратной связи.
    """
    COMPLETED = "completed"        
    TOO_HARD = "too_hard"          
    TOO_EASY = "too_easy"          
    NEW_TRACK = "new_track"        


class UserProfileRequest(BaseModel):
    """
    Модель входящих данных для профиля пользователя.
    Принимается от telegram бота после завершения опроса.
    """
    user_id: int = Field(..., description="Уникальный идентификатор пользователя в telegram")
    goal: str = Field(..., example="Python developer", description="Глобальная цель обучения")
    sphere: str = Field(..., example="Программирование", description="Область интересов")
    current_level: str = Field(..., example="beginner", description="Самооценка текущего уровня")
    skills: str = Field(..., example="Python, html", description="Имеющиеся навыки (строкой или списком)")
    preferred_format: str = Field(..., example="mixed", description="Предпочитаемый формат материалов")
    hours_per_week: int = Field(..., example=14, description="Количество часов, доступных для обучения в неделю")
    motivation: str = Field(..., example="новая профессия", description="Основной мотиватор пользователя")


class StepFeedbackRequest(BaseModel):
    """
    Модель входящих данных для обратной связи по конкретному шагу.
    """
    user_id: int = Field(..., description="Уникальный идентификатор пользователя в Telegram")
    step_number: int = Field(..., description="Порядковый номер шага в маршруте, который оценивается")
    action: FeedbackAction = Field(..., description="Выбранный вариант реакции (из Enum FeedbackAction)")


class Material(BaseModel):
    """
    Модель отдельного образовательного материала (курс, статья, видео).
    """
    title: str = Field(..., example="Базовые конструкции Python", description="Название материала")
    url: str = Field(..., example="https://stepik.org/...", description="Прямая ссылка на ресурс")
    source: str = Field(..., example="Stepik", description="Платформа или источник материала")
    duration: str = Field(..., example="2 часа", description="Примерное время прохождения")
    description: str = Field(..., example="Курс знакомит с основными конструкциями...", description="Краткое описание пользы материала")


class TrackStep(BaseModel):
    """
    Модель одного шага в образовательном маршруте.
    Может содержать один или несколько материалов для изучения.
    """
    step_number: int = Field(..., example=1, description="Порядковый номер шага")
    total_steps: int = Field(..., example=3, description="Общее количество шагов в маршруте")
    title: str = Field(..., example="Основы программирования на Python", description="Заголовок этапа")
    skill: str = Field(..., example="Знание базовых конструкций языка Python", description="Навык, приобретаемый на данном этапе")
    why_needed: str = Field(..., example="Необходимо понять основные принципы работы...", description="Объяснение от ИИ: зачем нужен этот шаг")
    career_impact: str = Field(..., example="Требуется в 90% вакансий для Junior Python-разработчиков", description="Влияние на карьерные перспективы")
    materials: List[Material] = Field(..., description="Список материалов для данного шага")
    completion_criteria: str = Field(..., example="Пройти все уроки и выполнить задания курса", description="Критерий успешного завершения шага")


class TrackResponse(BaseModel):
    """
    Модель ответа, содержащая полностью сформированный образовательный маршрут.
    """
    track_title: str = Field(..., example="Введение в разработку на Python", description="Общее название маршрута")
    track_description: str = Field(..., example="Этот маршрут разработан специально для...", description="Приветственное сообщение/описание от ИИ")
    steps: List[TrackStep] = Field(..., description="Массив шагов маршрута в хронологическом порядке")


class SphereFeedbackRequest(BaseModel):
    """Запрос на добавление новой сферы в каталог."""
    user_id: int = Field(..., description="Telegram user id")
    sphere: str = Field(..., description="Название сферы от пользователя")
    goal: Optional[str] = Field(None, description="Цель обучения (из опроса)")
    comment: Optional[str] = Field(None, description="Дополнительный комментарий")


class SphereFeedbackResponse(BaseModel):
    status: str = Field(..., example="success")
    message: str = Field(..., example="Спасибо! Мы учтём ваш запрос.")


class FeedbackResponse(BaseModel):
    """
    Модель ответа сервера на отправку обратной связи.
    """
    status: str = Field(..., example="success", description="Статус обработки запроса")
    message: str = Field(..., example="Отзыв сохранен.", description="Текстовое пояснение для пользователя или логов")
    is_track_updated: bool = Field(..., description="Флаг, указывающий, был ли перестроен маршрут на основе отзыва")
    new_track: Optional[TrackResponse] = Field(None, description="Обновленный объект маршрута (если is_track_updated == True)")
