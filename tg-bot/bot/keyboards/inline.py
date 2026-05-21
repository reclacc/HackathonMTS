from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from bot.schemas import FeedbackAction

# --- Опрос ---

SPHERES = [
    "Программирование",
    "Дизайн",
    "Маркетинг",
    "Аналитика",
    "Языки",
    "Другое",
]

LEVELS = [
    ("Новичок", "beginner"),
    ("Средний", "middle"),
    ("Продвинутый", "advanced"),
]

FORMATS = [
    ("Видео", "video"),
    ("Статьи", "text"),
    ("Статьи + Видео", "mixed"),
]

HOURS_OPTIONS = [5, 10, 15, 20]

MOTIVATIONS = [
    ("Новая профессия", "новая профессия"),
    ("Карьерный рост", "карьерный рост"),
    ("Хобби", "хобби"),
    ("Учебная цель", "учёба"),
    ("Другой ответ", "other"),
]

SURVEY_BACK_CALLBACK = "survey:back"


def _with_survey_back(markup: InlineKeyboardMarkup) -> InlineKeyboardMarkup:
    rows = [list(row) for row in markup.inline_keyboard]
    rows.append(
        [InlineKeyboardButton(text="⬅️ Назад", callback_data=SURVEY_BACK_CALLBACK)]
    )
    return InlineKeyboardMarkup(inline_keyboard=rows)


def survey_back_keyboard() -> InlineKeyboardMarkup:
    """Только «Назад» — для шагов с вводом текста."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="⬅️ Назад", callback_data=SURVEY_BACK_CALLBACK)]
        ]
    )


def sphere_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for label in SPHERES:
        builder.button(text=label, callback_data=f"sphere:{label}")
    builder.adjust(2)
    return _with_survey_back(builder.as_markup())


def level_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for label, value in LEVELS:
        builder.button(text=label, callback_data=f"level:{value}")
    builder.adjust(1)
    return _with_survey_back(builder.as_markup())


def format_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for label, value in FORMATS:
        builder.button(text=label, callback_data=f"format:{value}")
    builder.adjust(2)
    return _with_survey_back(builder.as_markup())


def hours_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for h in HOURS_OPTIONS:
        builder.button(text=f"{h} ч/нед", callback_data=f"hours:{h}")
    builder.button(text="Другое число", callback_data="hours:custom")
    builder.adjust(2)
    return _with_survey_back(builder.as_markup())


def motivation_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for label, value in MOTIVATIONS:
        builder.button(text=label, callback_data=f"motivation:{value}")
    builder.adjust(1)
    return _with_survey_back(builder.as_markup())


def confirm_profile_keyboard() -> InlineKeyboardMarkup:
    return _with_survey_back(
        InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(text="✅ Отправить", callback_data="profile:send"),
                    InlineKeyboardButton(text="✏️ Заново", callback_data="profile:restart"),
                ]
            ]
        )
    )


def generating_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="❌ Отменить ожидание", callback_data="generate:cancel")],
        ]
    )


def unsupported_sphere_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🎯 Новый опрос", callback_data="profile:restart")],
        ]
    )


def api_error_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🔄 Повторить запрос", callback_data="profile:send")],
            [InlineKeyboardButton(text="🎯 Новый опрос", callback_data="profile:restart")],
        ]
    )


# --- Маршрут и фидбек ---

FEEDBACK_BUTTONS: list[tuple[str, FeedbackAction]] = [
    ("😰 Сложно", FeedbackAction.TOO_HARD),
    ("😴 Просто", FeedbackAction.TOO_EASY),
    ("✅ Пройдено", FeedbackAction.COMPLETED),
    ("🔄 Новый маршрут", FeedbackAction.NEW_TRACK),
]


def step_feedback_keyboard(step_number: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for label, action in FEEDBACK_BUTTONS:
        builder.button(
            text=label,
            callback_data=f"fb:{step_number}:{action.value}",
        )
    builder.adjust(2)
    return builder.as_markup()


def track_step_keyboard(step_number: int, step_index: int, total_steps: int) -> InlineKeyboardMarkup:
    prev_index = max(0, step_index - 1)
    next_index = min(total_steps - 1, step_index + 1)
    builder = InlineKeyboardBuilder()
    builder.button(text="⬅️", callback_data=f"trk:nav:{prev_index}")
    builder.button(text=f"{step_index + 1}/{total_steps}", callback_data="trk:noop")
    builder.button(text="➡️", callback_data=f"trk:nav:{next_index}")
    for label, action in FEEDBACK_BUTTONS:
        builder.button(text=label, callback_data=f"trk:fb:{step_number}:{action.value}")
    builder.adjust(3, 2, 2)
    return builder.as_markup()


def track_nav_keyboard(has_steps: bool) -> InlineKeyboardMarkup:
    rows = []
    if has_steps:
        rows.append(
            [InlineKeyboardButton(text="📋 Показать маршрут снова", callback_data="track:show")]
        )
    rows.append(
        [InlineKeyboardButton(text="🎯 Новый опрос", callback_data="profile:restart")]
    )
    return InlineKeyboardMarkup(inline_keyboard=rows)
