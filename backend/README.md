# Progressors - Основной Бэкенд (FastAPI)

Ядро системы, отвечающее за бизнес-логику, оркестрацию запросов, управление базой данных PostgreSQL и первый этап RAG (префильтрацию образовательных материалов).

## Функционал
* **Сбор и сохранение профилей:** Принимает анкеты от Telegram-бота и выполняет UPSERT в таблицу `users`.
* **RAG Префильтрация:** Извлекает из PostgreSQL только релевантные курсы и статьи по сфере и уровню сложности, отсекая лишний контекст.
* **Менеджмент треков:** Сохраняет сгенерированные нейросетью маршруты в формате JSON.
* **Обработка обратной связи:** Обрабатывает фидбек по шагам («Пройдено» фиксирует в БД, «Сложно/Просто» передаёт на перегенерацию в ИИ).

## Быстрый старт (Локально)

1. Убедитесь, что у вас запущен PostgreSQL (локально или в Docker).
2. В папке `backend/` создайте файл `.env`:
```env
DATABASE_URL=postgresql://postgres:progressors_pass_2026@localhost:5432/progressors_db
AI_SERVICE_URL=http://localhost:8001
```
3. Запустите сервис виртуального окружения и сервер:
```bash
python -m venv .venv
source .venv/bin/activate          # Для Linux/macOS
.venv\Scripts\activate             # Для Windows

pip install -r requirements.txt
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

После запуска интерактивная документация Swagger будет доступна по адресу: `http://localhost:8000/docs`.

## Переменные окружения

| Переменная | Описание | Пример |
|--- |--- |--- |
| `DATABASE_URL` | Строка подключения к PostgreSQL | `postgresql://user:pass@localhost:5432/db` |
| `AI_SERVICE_URL` | URL-адрес запущенного ИИ-микросервиса | `http://localhost:8001` |