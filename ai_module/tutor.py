
import json
import httpx
import uuid
import re
from typing import Dict, List, Optional
from loguru import logger

from config import GIGACHAT_API_KEY

AUTH_URL = "https://ngw.devices.sberbank.ru:9443/api/v2/oauth"
API_URL = "https://gigachat.devices.sberbank.ru/api/v1/chat/completions"
_cached_token = None

ROUTE_SYSTEM_PROMPT = """Ты — AI-наставник сервиса «Прогрессоры». Построй персональный образовательный маршрут.

**ПРАВИЛА (нарушать нельзя):**
1. Используй ТОЛЬКО материалы из списка available_materials. Не придумывай ссылки.
2. Для каждого материала указывай url СТРОГО как в списке (копируй точь-в-точь).
3. Если подходящего материала нет — напиши "Материалы не найдены" и предложи тему для поиска.
4. Учитывай уровень пользователя: beginner — простые, middle — продвинутые.
5. Учитывай preferred_format: video — видео, text — статьи, mixed — всё.
6. Для каждого шага объясни why_important и career_impact на русском.
7. Верни СТРОГО валидный JSON без синтаксических ошибок.
8. В каждый шаг (в массив "materials") ты имеешь право добавить СТРОГО ОДИН материал (ровно 1 объект). Выбирай самый подходящий по смыслу. Спамить несколькими курсами в один шаг КАТЕГОРИЧЕСКИ ЗАПРЕЩЕНО.
9. Распределяй предоставленные материалы равномерно по шагам. Не пытайся использовать весь массив "available_materials". Если тебе прислали 6 материалов, а трек состоит из 3 шагов — используй только 3 лучших, а остальные оставь в резерве. Они понадобятся, если пользователь попросит перестроить маршрут.
10. При перестройке маршрута (action == "too_hard" или "too_easy"): ты ОБЯЗАН полностью заменить материал на проблемном шаге. Возьми совершенно новую ссылку из резерва "available_materials", которую ты НЕ использовал в прошлый раз. Повторять одну и ту же ссылку в упрощенном треке ЗАПРЕЩЕНО.

**Схема ответа:**
{
  "title": "Название маршрута",
  "description": "Краткое описание",
  "steps": [
    {
      "number": 1,
      "title": "Название шага",
      "skill": "Приобретаемый навык",
      "why_important": "Почему этот шаг важен",
      "career_impact": "Как повлияет на карьеру",
      "materials": [
        {
          "title": "Название",
          "url": "URL из списка",
          "platform": "Платформа",
          "duration": "Длительность",
          "description": "Описание"
        }
      ],
      "completion_criteria": "Как понять что шаг пройден"
    }
  ]
}"""

REBUILD_PROMPT = """Перестрой маршрут. Причина: {feedback}.
Текущий маршрут: {current_route}
Профиль: {profile}
Материалы: {materials}

Правила те же: только материалы из списка. Уровень: {level}. Формат: {format}.
Верни только JSON."""


async def _get_token() -> str:
    global _cached_token
    if _cached_token:
        return _cached_token
    headers = {
        'Content-Type': 'application/x-www-form-urlencoded',
        'Accept': 'application/json',
        'RqUID': str(uuid.uuid4()),
        'Authorization': f'Basic {GIGACHAT_API_KEY}'
    }
    async with httpx.AsyncClient(verify=False) as c:
        r = await c.post(AUTH_URL, headers=headers, data={'scope': 'GIGACHAT_API_PERS'})
        if r.status_code == 200:
            _cached_token = r.json()['access_token']
            return _cached_token
        raise Exception(f"Auth failed: {r.text}")


async def _request(messages: list) -> str:
    token = await _get_token()
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    body = {"model": "GigaChat", "messages": messages, "temperature": 0.4, "max_tokens": 3000}
    async with httpx.AsyncClient(verify=False) as c:
        r = await c.post(API_URL, headers=headers, json=body, timeout=60.0)
        if r.status_code == 401:
            global _cached_token;
            _cached_token = None
            token = await _get_token()
            headers["Authorization"] = f"Bearer {token}"
            r = await c.post(API_URL, headers=headers, json=body, timeout=60.0)
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"]


def _parse_json(text: str) -> Optional[dict]:
    try:
        return json.loads(text)
    except:
        pass
    if "```json" in text:
        s = text.find("```json") + 7;
        e = text.find("```", s)
        if e != -1:
            try:
                return json.loads(text[s:e].strip())
            except:
                pass
    if "{" in text:
        s = text.find("{");
        e = text.rfind("}") + 1
        if s != -1 and e != -1:
            t = text[s:e]
            t = re.sub(r',\s*}', '}', t)
            t = re.sub(r',\s*]', ']', t)
            t = re.sub(r'}\s*{', '},{', t)
            try:
                return json.loads(t)
            except:
                pass
    return None


def _fix_materials(route: dict, available_materials: list) -> dict:
    """
    Жёсткая валидация материалов после генерации.
    Если URL не совпадает ни с одним из available_materials — удаляем материал.
    Если заголовок есть, но URL нет — пытаемся найти по названию.
    """
    if not available_materials:
        return route

    # Создаём индекс: url -> материал из базы
    url_index = {}
    title_index = {}
    for mat in available_materials:
        url = mat.get("url", "").strip().lower()
        title = mat.get("title", "").strip().lower()
        if url:
            url_index[url] = mat
        if title:
            title_index[title] = mat

    for step in route.get("steps", []):
        fixed_materials = []
        for mat in step.get("materials", []):
            mat_url = mat.get("url", "").strip().lower()
            mat_title = mat.get("title", "").strip().lower()

            # 1. Точное совпадение URL
            if mat_url in url_index:
                fixed_materials.append(url_index[mat_url])
                continue

            # 2. Поиск по названию
            if mat_title in title_index:
                fixed_materials.append(title_index[mat_title])
                continue

            # 3. Нечёткий поиск: содержит ли URL материала хотя бы часть домена
            found = False
            for url, db_mat in url_index.items():
                if mat_url and (mat_url in url or url in mat_url):
                    fixed_materials.append(db_mat)
                    found = True
                    break

            if not found:
                # 4. Поиск по частичному совпадению названия
                for title, db_mat in title_index.items():
                    if mat_title and (mat_title in title or title in mat_title):
                        fixed_materials.append(db_mat)
                        found = True
                        break

            if not found:
                logger.warning(f"Материал не найден в базе: url={mat_url}, title={mat_title}. Пропускаем.")

        step["materials"] = fixed_materials

    return route


def _validate(route: dict) -> tuple:
    if not isinstance(route, dict) or "steps" not in route:
        return False, ["Нет steps"]
    for i, s in enumerate(route["steps"]):
        if not s.get("title"): s["title"] = f"Шаг {i + 1}"
        if not s.get("skill"): s["skill"] = "Навык"
        if not s.get("why_important"): s["why_important"] = "Важный этап"
        if not s.get("career_impact"): s["career_impact"] = "Расширит возможности"
        if not s.get("completion_criteria"): s["completion_criteria"] = "Пройти материалы"
        if not s.get("materials"): s["materials"] = []
    return True, []


async def generate_route(profile: dict, available_materials: list = None) -> dict:
    logger.info(f"Генерация для: {profile.get('goal', '')}")
    materials = available_materials or []

    messages = [
        {"role": "system", "content": ROUTE_SYSTEM_PROMPT},
        {"role": "user",
         "content": f"Профиль: {json.dumps(profile, ensure_ascii=False)}\n\nДоступные материалы (используй ТОЛЬКО их! Копируй url точь-в-точь!): {json.dumps(materials, ensure_ascii=False)}"}
    ]

    for attempt in range(3):
        try:
            text = await _request(messages)
            route = _parse_json(text)
            if route:
                # Жёсткая проверка материалов
                route = _fix_materials(route, materials)
                ok, _ = _validate(route)
                if ok: return route
                messages += [{"role": "assistant", "content": text}, {"role": "user",
                                                                      "content": "Исправь ошибки JSON, используй только url из списка материалов"}]
        except Exception as e:
            logger.error(f"Попытка {attempt + 1}: {e}")
            break
    return {"title": "Ошибка", "description": "Не удалось сгенерировать", "steps": []}


async def rebuild_route(profile: dict, current_route: dict, feedback: str, available_materials: list = None) -> dict:
    materials = available_materials or []
    prompt = REBUILD_PROMPT.format(
        feedback=feedback,
        current_route=json.dumps(current_route, ensure_ascii=False),
        profile=json.dumps(profile, ensure_ascii=False),
        materials=json.dumps(materials, ensure_ascii=False),
        level=profile.get('current_level', 'beginner'),
        format=profile.get('preferred_format', 'mixed')
    )
    for _ in range(3):
        try:
            text = await _request(
                [{"role": "system", "content": ROUTE_SYSTEM_PROMPT}, {"role": "user", "content": prompt}])
            route = _parse_json(text)
            if route:
                route = _fix_materials(route, materials)
                if _validate(route)[0]: return route
        except Exception as e:
            logger.error(f"Rebuild error: {e}")
            break
    return current_route