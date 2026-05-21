"""
Главный модуль backend приложения.
Инициализирует FastAPI сервер и описывает эндпоинты для работы с фронтендом/ботом.
"""

import os
import httpx
from fastapi import FastAPI, Depends, HTTPException
from schemas import (
    UserProfileRequest,
    TrackResponse,
    StepFeedbackRequest,
    FeedbackResponse,
    FeedbackAction,
    SphereFeedbackRequest,
    SphereFeedbackResponse,
)
import models
from database import engine, get_db
from sqlalchemy.orm import Session
import crud

# Автоматически создаются таблицы в PostgreSQL при запуске приложения
models.Base.metadata.create_all(bind=engine)

# Инициализация приложения FastAPI с метаданными для swagger документации
app = FastAPI(
    title="Progressors AI API",
    description="API для генерации и управления персональными образовательными маршрутами.",
    version="1.0.0"
)

# Базовый URL для микросервиса ИИ (извлекается из .env, по умолчанию имя сервиса в docker-compose)
AI_SERVICE_BASE_URL = os.getenv("AI_SERVICE_URL", "http://ai_service:8001").rstrip("/")


def _unsupported_sphere_detail(
    db: Session,
    *,
    user_id: int,
    sphere: str,
    goal: str | None = None,
    save_feedback: bool = True,
) -> dict:
    sphere = crud.normalize_sphere(sphere)
    feedback_saved = False
    if save_feedback:
        crud.save_sphere_feedback(db, user_id=user_id, sphere=sphere, goal=goal)
        feedback_saved = True
    return {
        "code": "unsupported_sphere",
        "message": (
            f"К сожалению, сфера «{sphere}» пока не поддерживается для персонального "
            f"маршрута с ИИ.\n\n"
            f"Мы сохранили ваш запрос — команда добавит материалы, когда сможет.\n"
            f"А пока можете начать с подборок ниже."
        ),
        "sphere": sphere,
        "fallback_materials": crud.get_fallback_navigators(sphere),
        "feedback_saved": feedback_saved,
    }


def _require_sphere_for_ai(
    db: Session,
    *,
    user_id: int,
    sphere: str,
    current_level: str,
    goal: str | None = None,
) -> list:
    if not crud.sphere_ready_for_ai(db, sphere, current_level):
        raise HTTPException(
            status_code=400,
            detail=_unsupported_sphere_detail(
                db, user_id=user_id, sphere=sphere, goal=goal
            ),
        )
    return crud.get_relevant_materials(db, sphere, current_level)


def enforce_single_material(track_data: dict) -> dict:
    """
    Гарантирует, что на каждом шаге трека будет строго один материал.
    Если ИИ проигнорировал промпт и насыпал кучу ссылок, мы спасаем UX.
    """
    if "steps" in track_data and isinstance(track_data["steps"], list):
        for step in track_data["steps"]:
            if "materials" in step and isinstance(step["materials"], list):
                if len(step["materials"]) > 1:
                    print(f"✂️ Бэкенд перехватил жадность ИИ на шаге {step.get('step_number')}: уменьшаем материалы с {len(step['materials'])} до 1.")
                    step["materials"] = [step["materials"][0]] # Оставляем только первый элемент
    return track_data

@app.post(
    "/api/v1/profile", 
    response_model=TrackResponse,
    summary="Создать профиль и получить маршрут",
    tags=["Образовательный маршрут"]
)
async def create_profile_and_generate_track(
    profile: UserProfileRequest, 
    db: Session = Depends(get_db)
):
    """
    Принимает данные опроса пользователя, сохраняет профиль в БД 
    и инициирует генерацию образовательного трека через AI-модуль.
    """
    
    # Сохранение профиля в бд
    db_user = db.query(models.UserModel).filter(models.UserModel.telegram_id == profile.user_id).first()
    
    user_data = {
        "goal": profile.goal,
        "sphere": profile.sphere,
        "current_level": profile.current_level,
        "skills": profile.skills,
        "preferred_format": profile.preferred_format,
        "hours_per_week": profile.hours_per_week,
        "motivation": profile.motivation
    }
    
    if not db_user:
        db_user = models.UserModel(telegram_id=profile.user_id, **user_data)
        db.add(db_user)
    else:
        for key, value in user_data.items():
            setattr(db_user, key, value)
    
    db.commit()

    relevant_materials = _require_sphere_for_ai(
        db,
        user_id=profile.user_id,
        sphere=profile.sphere,
        current_level=profile.current_level,
        goal=profile.goal,
    )

    # HTTP-запрос к микросервису ИИ
    payload_for_ai = {
        "profile": profile.model_dump(),
        "available_materials": relevant_materials
    }
    
    ai_endpoint = f"{AI_SERVICE_BASE_URL}/api/v1/profile"
    
    try:
        # 60 секунд, т.к. GigaChat генерирует ответ порциями
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(ai_endpoint, json=payload_for_ai)
            response.raise_for_status()
            track_data = response.json()
            track_data = enforce_single_material(track_data)
            
            # Сохранение сгенерированного трека в базу данных
            # Деактивируются прошлые треки пользователя, если они были
            db.query(models.TrackModel).filter(
                models.TrackModel.user_id == profile.user_id,
                models.TrackModel.is_active == True
            ).update({"is_active": False})
            
            # Создаем новую запись трека
            db_track = models.TrackModel(
                user_id=profile.user_id,
                current_step=1,
                is_active=True,
                full_track_json=track_data # Схема от ИИ идёт целиком в JSON-колонку
            )
            db.add(db_track)
            db.commit()
            
            return track_data

    except httpx.RequestError as exc:
        print(f"Ошибка связи с AI сервисом: {exc}")
        raise HTTPException(status_code=503, detail="Нейросеть временно недоступна. Попробуйте позже.")
    except httpx.HTTPStatusError as exc:
        print(f"AI сервис вернул ошибку {exc.response.status_code}: {exc.response.text}")
        raise HTTPException(status_code=502, detail="Ошибка генерации маршрута искусственным интеллектом.")


@app.post(
    "/api/v1/sphere-feedback",
    response_model=SphereFeedbackResponse,
    summary="Предложить новую сферу для каталога",
    tags=["Обратная связь"],
)
async def submit_sphere_feedback(
    body: SphereFeedbackRequest,
    db: Session = Depends(get_db),
):
    crud.save_sphere_feedback(
        db,
        user_id=body.user_id,
        sphere=body.sphere,
        goal=body.goal,
        comment=body.comment,
    )
    return {
        "status": "success",
        "message": "Спасибо! Мы учли вашу сферу и постараемся добавить материалы.",
    }


@app.post(
    "/api/v1/feedback", 
    response_model=FeedbackResponse,
    summary="Отправить обратную связь по шагу",
    tags=["Обратная связь"]
)
async def send_feedback(
    feedback: StepFeedbackRequest,
    db: Session = Depends(get_db)
):
    """
    Обрабатывает оценку шага пользователем.
    Если пройдено - обновляет шаг. Если сложно/просто - инициирует перестройку трека.
    """
    # Поиск пользователя и его текущего активного трек в БД
    db_user = db.query(models.UserModel).filter(models.UserModel.telegram_id == feedback.user_id).first()
    db_track = db.query(models.TrackModel).filter(
        models.TrackModel.user_id == feedback.user_id,
        models.TrackModel.is_active == True
    ).first()

    if not db_user or not db_track:
        raise HTTPException(status_code=404, detail="Активный образовательный маршрут не найден.")

    # Сценарий А: Пользователь успешно зафиксировал прохождение шага
    if feedback.action == FeedbackAction.COMPLETED:
        db_track.current_step = feedback.step_number + 1
        db.commit()
        return {
            "status": "success",
            "message": f"Поздравляем! Шаг {feedback.step_number} успешно пройден. Переходим к следующему!",
            "is_track_updated": False,
            "new_track": None
        }

    # Сценарий Б: Полная генерация трека с нуля (кнопка "Новый маршрут")
    if feedback.action == FeedbackAction.NEW_TRACK:
        print(f"🔄 Запрос нового маршрута с нуля для пользователя {feedback.user_id}")
        
        relevant_materials = _require_sphere_for_ai(
            db,
            user_id=feedback.user_id,
            sphere=db_user.sphere,
            current_level=db_user.current_level,
            goal=db_user.goal,
        )

        # Отправляем в ИИ-микросервис на эндпоинт первичного профиля
        ai_endpoint = f"{AI_SERVICE_BASE_URL}/api/v1/profile"
        payload_for_ai = {
            "profile": {
                "user_id": db_user.telegram_id,
                "goal": db_user.goal,
                "sphere": db_user.sphere,
                "current_level": db_user.current_level,
                "skills": db_user.skills or "",
                "preferred_format": db_user.preferred_format or "mixed",
                "hours_per_week": db_user.hours_per_week or 10,
                "motivation": db_user.motivation or ""
            },
            "available_materials": relevant_materials
        }
        
        try:
            async with httpx.AsyncClient(timeout=60.0) as client:
                response = await client.post(ai_endpoint, json=payload_for_ai)
                response.raise_for_status()
                new_track_data = response.json()
                
                # Принудительно оставляем по 1 материалу на шаг
                new_track_data = enforce_single_material(new_track_data)
                
                # Деактивируем старый трек
                db_track.is_active = False
                
                # Сохраняем новый трек в базу данных
                new_db_track = models.TrackModel(
                    user_id=feedback.user_id,
                    current_step=1,
                    is_active=True,
                    full_track_json=new_track_data
                )
                db.add(new_db_track)
                db.commit()
                
                return {
                    "status": "success",
                    "message": "Маршрут полностью перестроен с нуля по вашему запросу!",
                    "is_track_updated": True,
                    "new_track": new_track_data
                }
        except (httpx.RequestError, httpx.HTTPStatusError) as exc:
            print(f"Ошибка полной регенерации трека: {exc}")
            raise HTTPException(status_code=502, detail="Ошибка генерации нового маршрута через ИИ.")

    # Сценарий В: Адаптивное изменение трека нейросетью (Сложно / Просто)
    try:
        relevant_materials = _require_sphere_for_ai(
            db,
            user_id=feedback.user_id,
            sphere=db_user.sphere,
            current_level=db_user.current_level,
            goal=db_user.goal,
        )
    except HTTPException as exc:
        detail = exc.detail if isinstance(exc.detail, dict) else {}
        return {
            "status": "error",
            "message": detail.get(
                "message",
                "Сфера не поддерживается для адаптации маршрута через ИИ.",
            ),
            "is_track_updated": False,
            "new_track": None,
        }

    payload_for_ai = {
        "user_id": feedback.user_id,
        "step_number": feedback.step_number,
        "action": feedback.action.value,
        "current_track": db_track.full_track_json,
        "profile": {
            "user_id": db_user.telegram_id,
            "goal": db_user.goal,
            "sphere": db_user.sphere,
            "current_level": db_user.current_level,
            "skills": db_user.skills or "",
            "preferred_format": db_user.preferred_format or "mixed",
            "hours_per_week": db_user.hours_per_week or 10,
            "motivation": db_user.motivation or ""
        },
        "available_materials": relevant_materials
    }

    ai_endpoint = f"{AI_SERVICE_BASE_URL}/api/v1/feedback"

    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(ai_endpoint, json=payload_for_ai)
            response.raise_for_status()
            ai_response = response.json()

            # Если ИИ прислал обновление трека, валидируем, сохраняем и возвращаем
            if ai_response.get("is_track_updated") and ai_response.get("new_track"):
                ai_response["new_track"] = enforce_single_material(ai_response["new_track"])
                
                db_track.is_active = False
                
                new_db_track = models.TrackModel(
                    user_id=feedback.user_id,
                    current_step=1,
                    is_active=True,
                    full_track_json=ai_response["new_track"]
                )
                db.add(new_db_track)
                db.commit()

            return ai_response

    except (httpx.RequestError, httpx.HTTPStatusError) as exc:
        print(f"Ошибка перестройки трека в AI модуле: {exc}")
        return {
            "status": "error",
            "message": "Не удалось адаптировать маршрут в нейросети, но ваш отзыв зафиксирован локально.",
            "is_track_updated": False,
            "new_track": None
        }

@app.get(
    "/api/v1/track/{user_id}",
    response_model=TrackResponse,
    summary="Получить текущий активный маршрут пользователя",
    tags=["Образовательный маршрут"]
)
async def get_user_track(user_id: int, db: Session = Depends(get_db)):
    """
    Находит активный трек пользователя в базе данных и возвращает его боту.
    """
    db_track = db.query(models.TrackModel).filter(
        models.TrackModel.user_id == user_id,
        models.TrackModel.is_active == True
    ).first()

    if not db_track:
        raise HTTPException(status_code=404, detail="Активный образовательный маршрут не найден.")

    # Возвращаем JSON-структуру трека, сохраненную в базе
    return db_track.full_track_json
