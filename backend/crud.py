"""
Модуль для операций с базой данных (CRUD).
RAG: только материалы из БД по поддерживаемым сферам.
"""

from __future__ import annotations

import urllib.parse
from typing import List, Dict

from sqlalchemy.orm import Session

import models

# Сферы из опроса бота (без «Другое»)
SUPPORTED_SPHERES = frozenset({
    "Программирование",
    "Дизайн",
    "Маркетинг",
    "Аналитика",
    "Языки",
})

_SPHERE_CANONICAL = {s.lower(): s for s in SUPPORTED_SPHERES}

FALLBACK_DISCLAIMER = (
    " Мы постепенно расширяем каталог — пока можете начать обучение с этих подборок."
)


def normalize_sphere(sphere: str) -> str:
    s = sphere.strip()
    return _SPHERE_CANONICAL.get(s.lower(), s)


def is_supported_sphere(sphere: str) -> bool:
    return normalize_sphere(sphere) in SUPPORTED_SPHERES


def get_db_materials(
    db: Session,
    sphere: str,
    current_level: str,
    limit: int = 15,
) -> List[Dict]:
    """Материалы только из БД, без внешних навигаторов."""
    materials = (
        db.query(models.MaterialModel)
        .filter(
            models.MaterialModel.sphere == normalize_sphere(sphere),
            models.MaterialModel.difficulty == current_level,
        )
        .limit(limit)
        .all()
    )
    return [
        {
            "item_id": m.id,
            "title": m.title,
            "url": m.url,
            "source": m.source,
            "duration": m.duration if m.duration else "~",
            "description": m.description if m.description else "",
        }
        for m in materials
    ]


def sphere_ready_for_ai(db: Session, sphere: str, current_level: str) -> bool:
    """Сфера из списка и в БД есть материалы для уровня."""
    if not is_supported_sphere(sphere):
        return False
    return len(get_db_materials(db, sphere, current_level, limit=1)) > 0


def get_relevant_materials(
    db: Session,
    sphere: str,
    current_level: str,
    limit: int = 15,
) -> List[Dict]:
    """
    Материалы для ИИ: только из локальной БД.
    Вызывать после sphere_ready_for_ai.
    """
    return get_db_materials(db, sphere, current_level, limit=limit)


def get_fallback_navigators(sphere: str) -> List[Dict]:
    """Внешние ссылки, если персональный маршрут недоступен."""
    sphere = normalize_sphere(sphere)
    safe_query = urllib.parse.quote(sphere)
    disclaimer = FALLBACK_DISCLAIMER

    return [
        {
            "item_id": 991,
            "title": f"Каталог бесплатных курсов по теме «{sphere}» на Stepik",
            "url": f"https://stepik.org/catalog/search?free=true&lang=ru&q={safe_query}",
            "source": "Stepik",
            "duration": "Индивидуально",
            "description": (
                "Подборка бесплатных курсов на русском по вашему запросу."
                + disclaimer
            ),
        },
        {
            "item_id": 992,
            "title": f"Пошаговые инструкции по теме «{sphere}» на WikiHow",
            "url": f"https://ru.wikihow.com/wikiHowTo?search={safe_query}",
            "source": "WikiHow",
            "duration": "10–20 мин / статья",
            "description": (
                "Прикладные текстовые гайды и пошаговые инструкции."
                + disclaimer
            ),
        },
        {
            "item_id": 993,
            "title": f"Видеоуроки по теме «{sphere}» на Rutube",
            "url": f"https://rutube.ru/search/?query={safe_query}",
            "source": "Rutube",
            "duration": "от 15 минут",
            "description": (
                "Видеолекции и мастер-классы на Rutube."
                + disclaimer
            ),
        },
    ]


def save_sphere_feedback(
    db: Session,
    *,
    user_id: int,
    sphere: str,
    goal: str | None = None,
    comment: str | None = None,
) -> models.SphereFeedbackModel:
    row = models.SphereFeedbackModel(
        user_id=user_id,
        sphere=normalize_sphere(sphere),
        goal=(goal or "").strip() or None,
        comment=(comment or "").strip() or None,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row
