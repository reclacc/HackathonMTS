# Progressors — Telegram-бот

Клиент для FastAPI-бэкенда: собирает профиль пользователя в диалоге, отправляет на `/api/v1/profile`, показывает маршрут и передаёт обратную связь на `/api/v1/feedback`.

Контракт API совпадает с `backend/schemas.py`.

## Быстрый старт

1. Создайте бота у [@BotFather](https://t.me/BotFather), получите `BOT_TOKEN`.
2. Запустите бэкенд (см. `../backend` или `docker compose up backend db`).
3. В папке `tg-bot`:

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
pip install -r requirements.txt
copy .env.example .env          # укажите BOT_TOKEN и API_BASE_URL
python run.py
```

## Переменные окружения

| Переменная     | Описание                          | По умолчанию              |
|----------------|-----------------------------------|---------------------------|
| `BOT_TOKEN`    | Токен Telegram-бота               | — (обязательно)           |
| `API_BASE_URL` | URL FastAPI (`/api/v1/...`)       | `http://localhost:8000`   |
| `API_TIMEOUT`  | Таймаут запроса к API (сек)       | `25`                      |

Бэкенд для полного сценария: `cd backend && uvicorn main:app --reload` (нужен `.env` с `DATABASE_URL`) или `docker compose up backend db`.

## Сценарий для жюри

1. `/start` — приветствие и начало опроса (7 вопросов).
2. Подтверждение профиля → запрос на бэкенд → выдача маршрута (заголовок + шаги с материалами).
3. Под каждым шагом — кнопки: **Пройдено**, **Сложно**, **Просто**, **Новый маршрут**.
4. `/track` — показ активного маршрута (из памяти или `GET /api/v1/track/{user_id}`).
5. `/survey` — новый опрос.

**Шаг 7 (мотивация)** — поле `motivation` в API; влияет на акцент маршрута (карьера, хобби, учёба).

## Структура

```
tg-bot/
  bot/
    api_client.py      # HTTP к бэкенду
    schemas.py         # зеркало backend/schemas.py
    handlers/          # опрос, маршрут, фидбек
    keyboards/         # inline-кнопки
    formatters/        # HTML-сообщения
    states/            # FSM опроса
  run.py
```

## Docker

Из корня репозитория (после добавления сервиса в compose):

```bash
docker compose up -d backend db
# в .env корня и tg-bot задать BOT_TOKEN
docker compose up tg-bot
```

## Интеграция с бэкендом

| Действие бота              | API                          |
|----------------------------|------------------------------|
| Завершение опроса          | `POST /api/v1/profile`       |
| Кнопки под шагом           | `POST /api/v1/feedback`      |

Поля профиля: `user_id`, `goal`, `sphere`, `current_level`, `skills`, `preferred_format`, `hours_per_week`, `motivation`.

Действия фидбека: `completed`, `too_hard`, `too_easy`, `new_track`.
