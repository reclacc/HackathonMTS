"""
Модуль для операций с базой данных (CRUD).
Здесь находится логика извлечения данных для RAG.
"""

from sqlalchemy.orm import Session
from models import MaterialModel
from typing import List, Dict

def get_relevant_materials(db: Session, sphere: str, current_level: str, limit: int = 15) -> List[Dict]:
    """
    Извлекает подходящие образовательные материалы из БД.
    Это первый этап RAG: поиск контекста перед отправкой в LLM.
    """
    
    # Запрос к бд с фильтрацией по сфере и уровню
    materials = db.query(MaterialModel).filter(
        MaterialModel.sphere == sphere,
        # Вообще в идеале маппить уровни (напр, если юзер "beginner", 
        # то берём материалы со сложностью "beginner" или "1")
        MaterialModel.difficulty == current_level 
    ).limit(limit).all()

    # Если база пустая или по фильтрам ничего не нашлось, 
    # возвращаем хоть что-то (ахаха), чтоб ИИ не упал
    if not materials:
        materials = db.query(MaterialModel).limit(5).all()

    formatted_materials = []
    for m in materials:
        formatted_materials.append({
            "item_id": m.id,
            "title": m.title,
            "url": m.url,
            "source": m.source,
            "duration": m.duration,
            "description": m.description
        })
        
    return formatted_materials
