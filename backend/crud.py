"""
Модуль для операций с базой данных (CRUD).
Реализует гибридный RAG: поиск по локальной БД + генерация надежных внешних поисковых навигаторов.
"""

from sqlalchemy.orm import Session
import models
import urllib.parse
from typing import List, Dict

def get_relevant_materials(db: Session, sphere: str, current_level: str, limit: int = 15) -> List[Dict]:
    """
    Извлекает подходящие образовательные материалы из БД.
    Если сфера уникальная (пользователь выбрал 'Другое' и ввел текст) -
    динамически собирает рабочие навигационные ссылки на Stepik, WikiHow и Rutube.
    """
    
    # Запрос к бд с фильтрацией по сфере и уровню
    materials = db.query(models.MaterialModel).filter(
        models.MaterialModel.sphere.ilike(f"%{sphere}%"),
        models.MaterialModel.difficulty == current_level 
    ).limit(limit).all()

    formatted_materials = []
    for m in materials:
        formatted_materials.append({
            "item_id": m.id,
            "title": m.title,
            "url": m.url,
            "source": m.source,
            "duration": m.duration if m.duration else "~",
            "description": m.description if m.description else ""
        })

    # fallback: Если база пустая (пользователь выбрал "Другое" и ввёл кулинарию/ветеринарию)
    if not formatted_materials:
        print(f"⚠️ В локальной БД нет курсов по сфере '{sphere}'. Генерируем внешние навигаторы...")
        
        safe_query = urllib.parse.quote(sphere.strip())
        
        # Ресурс 1: Stepik
        formatted_materials.append({
            "item_id": 991,
            "title": f"Каталог бесплатных курсов по теме «{sphere}» на Stepik",
            "url": f"https://stepik.org/catalog/search?free=true&lang=ru&q={safe_query}",
            "source": "Stepik",
            "duration": "Индивидуально",
            "description": f"Прямая ссылка на официальный отфильтрованный каталог Stepik. Внутри только бесплатные интерактивные курсы на русском языке по вашему запросу."
        })
        
        # Ресурс 2: WikiHow (Пошаговые текстовые инструкции и статьи)
        formatted_materials.append({
            "item_id": 992,
            "title": f"Пошаговые инструкции и руководства по теме «{sphere}» на WikiHow",
            "url": f"https://ru.wikihow.com/wikiHowTo?search={safe_query}",
            "source": "WikiHow",
            "duration": "10-20 мин / статья",
            "description": "Прикладные иллюстрированные гайды от экспертов сообщества. Идеально подходит для разбора конкретных практических шагов."
        })
        
        # Ресурс 3: Rutube (Видеоуроки, лекции и мастер-классы)
        formatted_materials.append({
            "item_id": 993,
            "title": f"Видеоуроки и обучающие видео по теме «{sphere}» на Rutube",
            "url": f"https://rutube.ru/search/?query={safe_query}",
            "source": "Rutube",
            "duration": "от 15 минут",
            "description": "Прямая ссылка на видеовыдачу российской платформы Rutube. Свежие мастер-классы, лекции и практические разборы в видеоформате."
        })
        
    return formatted_materials
