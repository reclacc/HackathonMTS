"""Форматирование маршрута для Telegram (HTML)."""

from html import escape

from bot.schemas import Material, TrackResponse, TrackStep

LEVEL_LABELS = {
    "beginner": "Новичок",
    "middle": "Средний",
    "advanced": "Продвинутый",
}

FORMAT_LABELS = {
    "video": "Видео",
    "text": "Статьи",
    "mixed": "Статьи + Видео",
}

MOTIVATION_LABELS = {
    "новая профессия": "Новая профессия",
    "карьерный рост": "Карьерный рост",
    "хобби": "Хобби",
    "учёба": "Учебная цель",
}


def _e(text: str) -> str:
    return escape(text)


def format_motivation_display(motivation: str) -> str:
    """Пресеты — с заглавной; свой вариант («Другое») — как ввёл пользователь."""
    if motivation in MOTIVATION_LABELS:
        return MOTIVATION_LABELS[motivation]
    return motivation


def format_profile_summary(data: dict) -> str:
    level = LEVEL_LABELS.get(data["current_level"], data["current_level"])
    preferred_format = FORMAT_LABELS.get(data["preferred_format"], data["preferred_format"])
    motivation = format_motivation_display(data["motivation"])
    return (
        "<b>📋 Ваш профиль</b>\n\n"
        f"🎯 <b>Цель:</b> {_e(data['goal'])}\n"
        f"📂 <b>Сфера:</b> {_e(data['sphere'])}\n"
        f"📊 <b>Уровень:</b> {_e(level)}\n"
        f"🛠 <b>Навыки:</b> {_e(data['skills'])}\n"
        f"📺 <b>Формат:</b> {_e(preferred_format)}\n"
        f"⏱ <b>Часов в неделю:</b> {data['hours_per_week']}\n"
        f"🔥 <b>Мотивация:</b> {_e(motivation)}\n"
        "Всё верно? Нажмите «Отправить», чтобы получить маршрут."
    )


def format_track_header(track: TrackResponse) -> str:
    return (
        f"<b>🗺 {_e(track.track_title)}</b>\n\n"
        f"{_e(track.track_description)}"
    )


def format_material(m: Material, index: int) -> str:
    return (
        f"  <b>{index}. {_e(m.title)}</b>\n"
        f"  🔗 <a href=\"{m.url}\">{_e(m.source)}</a> · ⏱ {_e(m.duration)}\n"
        f"  <i>{_e(m.description)}</i>"
    )


def format_step(step: TrackStep) -> str:
    materials_block = "\n".join(
        format_material(m, i) for i, m in enumerate(step.materials, start=1)
    )
    if not materials_block:
        materials_block = "  <i>Материалы появятся после генерации маршрута на сервере.</i>"

    return (
        f"<b>Шаг {step.step_number} из {step.total_steps}</b>\n"
        f"<b>📌 {_e(step.title)}</b>\n\n"
        f"🎓 <b>Навык:</b> {_e(step.skill)}\n"
        f"💡 <b>Зачем:</b> {_e(step.why_needed)}\n"
        f"💼 <b>Карьера:</b> {_e(step.career_impact)}\n\n"
        f"<b>📚 Материалы:</b>\n{materials_block}\n\n"
        f"✅ <b>Критерий завершения:</b> {_e(step.completion_criteria)}"
    )


def format_track_single_message(track: TrackResponse, step_index: int) -> str:
    if not track.steps:
        return format_empty_track()
    return format_step(track.steps[step_index])


def format_unsupported_sphere(
    message: str,
    fallback_materials: list,
    *,
    feedback_saved: bool,
) -> str:
    lines = [f"<b>📭 Сфера пока недоступна</b>\n\n{_e(message)}"]
    if feedback_saved:
        lines.append(
            "\n\n<i>✅ Ваш запрос на добавление сферы уже сохранён в нашей базе.</i>"
        )
    if fallback_materials:
        lines.append("\n\n<b>Пока можно начать здесь:</b>")
        for i, m in enumerate(fallback_materials, start=1):
            title = _e(m.get("title", "Материал"))
            url = m.get("url", "")
            source = _e(m.get("source", ""))
            desc = _e(m.get("description", ""))
            lines.append(f"\n{i}. <b>{title}</b>\n🔗 <a href=\"{url}\">{source}</a>")
            if desc:
                lines.append(f"\n<i>{desc}</i>")
    return "".join(lines)


def format_empty_track() -> str:
    return (
        "<b>⏳ Маршрут в процессе генерации</b>\n\n"
        "Сервер принял ваш профиль. Когда ИИ-модуль на бэкенде будет готов, "
        "здесь появятся пошаговые материалы.\n\n"
        "Пока можно нажать «Показать маршрут снова» после обновления бэкенда "
        "или пройти опрос заново."
    )
