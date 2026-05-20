# ai/dialogue.py
import json
import httpx
from typing import Dict, List, Optional
from loguru import logger
import uuid

from config import GIGACHAT_API_KEY

# URL для авторизации и API
AUTH_URL = "https://ngw.devices.sberbank.ru:9443/api/v2/oauth"
API_URL = "https://gigachat.devices.sberbank.ru/api/v1/chat/completions"

# Кэш для токена
_cached_token = None
_cached_token_expiry = None


async def _get_access_token() -> str:
    """Получает Access Token через Authorization Key"""
    global _cached_token

    if _cached_token:
        return _cached_token

    headers = {
        'Content-Type': 'application/x-www-form-urlencoded',
        'Accept': 'application/json',
        'RqUID': str(uuid.uuid4()),
        'Authorization': f'Basic {GIGACHAT_API_KEY}'
    }

    async with httpx.AsyncClient(verify=False) as client:
        response = await client.post(
            AUTH_URL,
            headers=headers,
            data={'scope': 'GIGACHAT_API_PERS'}
        )

        if response.status_code == 200:
            token_data = response.json()
            _cached_token = token_data['access_token']
            logger.info("Access Token получен")
            return _cached_token
        else:
            logger.error(f"Ошибка получения токена: {response.status_code} - {response.text}")
            raise Exception(f"Auth failed: {response.text}")


# Системный промпт для формирования профиля
SYSTEM_PROMPT = """Ты — AI-наставник в сервисе «Прогрессоры». 
Твоя задача — помочь пользователю сформулировать цель обучения и собрать профиль.

Правила:
1. Задавай вопросы последовательно и дружелюбно
2. Если пользователь затрудняется с ответом, предложи варианты
3. Не ограничивайся IT — поддерживай любые сферы
4. Определи реальный уровень через уточняющие вопросы
5. В конце диалога сформируй структурированный профиль в формате JSON

Структура профиля (верни ТОЛЬКО JSON, без лишнего текста):
{
    "goal": "Цель (должность, навык, проект)",
    "field": "Сфера (программирование, дизайн, маркетинг, кулинария...)",
    "current_level": "beginner/junior/middle/senior",
    "existing_skills": ["навык1", "навык2"],
    "learning_style": "video/text/practice/mixed",
    "time_per_week": "часов в неделю",
    "motivation": "Почему хочет учиться"
}"""


async def process_dialogue(
        messages: List[Dict],
        user_message: str
) -> Dict:
    """
    Обрабатывает сообщение пользователя и ведет диалог.
    Возвращает: {"response": "ответ бота", "profile": {...}} (если профиль готов)
    """
    try:
        # Получаем токен
        access_token = await _get_access_token()

        # Формируем историю диалога
        chat_messages = [
            {"role": "system", "content": SYSTEM_PROMPT}
        ]

        for msg in messages[-10:]:
            chat_messages.append({
                "role": msg["role"],
                "content": msg["content"]
            })

        chat_messages.append({
            "role": "user",
            "content": user_message
        })

        # Отправляем запрос
        async with httpx.AsyncClient(verify=False) as client:
            response = await client.post(
                API_URL,
                headers={
                    "Authorization": f"Bearer {access_token}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": "GigaChat",
                    "messages": chat_messages,
                    "temperature": 0.7,
                    "max_tokens": 2000
                },
                timeout=30.0
            )

            if response.status_code == 401:
                # Токен истёк, сбрасываем кэш и пробуем ещё раз
                global _cached_token
                _cached_token = None
                access_token = await _get_access_token()

                response = await client.post(
                    API_URL,
                    headers={
                        "Authorization": f"Bearer {access_token}",
                        "Content-Type": "application/json"
                    },
                    json={
                        "model": "GigaChat",
                        "messages": chat_messages,
                        "temperature": 0.7,
                        "max_tokens": 2000
                    },
                    timeout=30.0
                )

            response.raise_for_status()
            result = response.json()

            assistant_text = result["choices"][0]["message"]["content"]

            # Пытаемся распарсить JSON
            try:
                if "```json" in assistant_text:
                    json_start = assistant_text.find("```json") + 7
                    json_end = assistant_text.find("```", json_start)
                    json_text = assistant_text[json_start:json_end].strip()
                elif "{" in assistant_text:
                    json_start = assistant_text.find("{")
                    json_end = assistant_text.rfind("}") + 1
                    json_text = assistant_text[json_start:json_end]
                else:
                    json_text = assistant_text

                profile = json.loads(json_text)

                required_fields = ["goal", "field", "current_level"]
                if all(field in profile for field in required_fields):
                    return {
                        "response": "Отлично! Я проанализировал твои ответы и подготовил профиль.",
                        "profile": profile
                    }
                else:
                    return {
                        "response": assistant_text,
                        "profile": None
                    }

            except (json.JSONDecodeError, ValueError):
                return {
                    "response": assistant_text,
                    "profile": None
                }

    except Exception as e:
        logger.error(f"Ошибка: {e}")
        return {
            "response": "Извини, произошла ошибка. Попробуем ещё раз?",
            "profile": None
        }