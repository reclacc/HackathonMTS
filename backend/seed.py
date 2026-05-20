"""
Скрипт для первичного наполнения (seeding) базы данных образовательными материалами.
"""
import os
import json
from sqlalchemy.orm import Session
from database import SessionLocal, engine
import models

# Автоматически создаем таблицы, если их нет
models.Base.metadata.create_all(bind=engine)

def seed_materials(json_path: str = "initial_materials.json"):
    if not os.path.exists(json_path):
        print(f"❌ Файл {json_path} не найден! Сначала создайте его.")
        return

    with open(json_path, "r", encoding="utf-8") as f:
        materials_data = json.load(f)

    db: Session = SessionLocal()
    try:
        count_added = 0
        count_updated = 0
        
        for item in materials_data:
            # Ищем материал по URL, чтобы избегать дубликатов
            existing_material = db.query(models.MaterialModel).filter(
                models.MaterialModel.url == item["url"]
            ).first()
            
            if existing_material:
                # Обновляем теги и описание, если материал уже существует
                existing_material.title = item["title"]
                existing_material.source = item["source"]
                existing_material.duration = item["duration"]
                existing_material.description = item["description"]
                existing_material.sphere = item["sphere"]
                existing_material.difficulty = item["difficulty"]
                count_updated += 1
            else:
                # Добавляем новый
                new_material = models.MaterialModel(
                    title=item["title"],
                    url=item["url"],
                    source=item["source"],
                    duration=item["duration"],
                    description=item["description"],
                    sphere=item["sphere"],
                    difficulty=item["difficulty"]
                )
                db.add(new_material)
                count_added += 1
                
        db.commit()
        print(f"✅ База данных успешно обновлена!")
        print(f"📥 Добавлено новых материалов: {count_added}")
        print(f"🔄 Обновлено существующих: {count_updated}")
        
    except Exception as e:
        db.rollback()
        print(f"💥 Ошибка при наполнении БД: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    seed_materials()
