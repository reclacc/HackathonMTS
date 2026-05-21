import logging

from aiogram import F, Router
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from bot.api_client import ApiError, UnsupportedSphereError, api
from bot.formatters.track import format_profile_summary, format_unsupported_sphere
from bot.generation import begin as gen_begin, cancel as gen_cancel, is_cancelled
from bot.handlers.track import send_track_to_user
from bot.keyboards.reply import main_menu_keyboard
from bot.keyboards.inline import (
    SURVEY_BACK_CALLBACK,
    api_error_keyboard,
    unsupported_sphere_keyboard,
    confirm_profile_keyboard,
    format_keyboard,
    generating_keyboard,
    hours_keyboard,
    level_keyboard,
    motivation_keyboard,
    sphere_keyboard,
    survey_back_keyboard,
)
from bot.schemas import UserProfileRequest
from bot.states.survey import SurveyStates
from bot.survey_flow import clear_survey_message, show_survey_step

logger = logging.getLogger(__name__)
router = Router()

PROFILE_KEYS = (
    "goal",
    "sphere",
    "current_level",
    "skills",
    "preferred_format",
    "hours_per_week",
    "motivation",
)

TOTAL_STEPS = 7

_GOAL_TEXT = (
    f"<b>🎯 Шаг 1/{TOTAL_STEPS}</b>\n\n"
    "Какая у вас <b>главная цель</b> обучения?\n"
    "<i>Например: «Стать frontend-разработчиком» или «Научиться готовить выпечку»</i>"
)
_SPHERE_TEXT = (
    f"<b>📂 Шаг 2/{TOTAL_STEPS}</b>\n\nВыберите <b>сферу интересов</b> или напишите свою:"
)
_SPHERE_OTHER_TEXT = (
    f"<b>📂 Шаг 2/{TOTAL_STEPS}</b>\n\n"
    "Выберите <b>сферу интересов</b> или напишите свою.\n"
    "Напишите вашу сферу текстом:"
)
_LEVEL_TEXT = f"<b>📊 Шаг 3/{TOTAL_STEPS}</b>\n\nОцените свой <b>текущий уровень</b>:"
_SKILLS_TEXT = (
    f"<b>🛠 Шаг 4/{TOTAL_STEPS}</b>\n\n"
    "Какие <b>навыки</b> у вас уже есть?\n"
    "<i>Через запятую или «пока нет»</i>"
)
_FORMAT_TEXT = (
    f"<b>📺 Шаг 5/{TOTAL_STEPS}</b>\n\nКакой <b>формат материалов</b> предпочитаете?"
)
_HOURS_TEXT = (
    f"<b>⏱ Шаг 6/{TOTAL_STEPS}</b>\n\n"
    "Сколько <b>часов в неделю</b> готовы уделять обучению?"
)
_HOURS_CUSTOM_TEXT = (
    f"<b>⏱ Шаг 6/{TOTAL_STEPS}</b>\n\n"
    "Сколько <b>часов в неделю</b> готовы уделять обучению?\n"
    "Введите число часов в неделю (например, 8):"
)
_MOTIVATION_TEXT = (
    f"<b>🔥 Шаг 7/{TOTAL_STEPS} — мотивация</b>\n\n"
    "Зачем вам это обучение?"
)
_MOTIVATION_OTHER_TEXT = (
    f"<b>🔥 Шаг 7/{TOTAL_STEPS} — мотивация</b>\n\n"
    "Зачем вам это обучение?\n"
    "Напишите ваш вариант мотивации:"
)


async def _show_goal(
    bot,
    chat_id: int,
    state: FSMContext,
    *,
    bot_question: Message | None = None,
    hide_menu: bool = False,
) -> None:
    await state.set_state(SurveyStates.goal)
    await state.update_data(survey_sphere_custom=False)
    await show_survey_step(
        bot,
        chat_id,
        state,
        _GOAL_TEXT,
        bot_question=bot_question,
        replace_step_message=bot_question is not None,
        hide_menu=hide_menu,
    )


async def _show_sphere(
    bot, chat_id: int, state: FSMContext, *, bot_question: Message | None = None
) -> None:
    await state.set_state(SurveyStates.sphere)
    await state.update_data(survey_sphere_custom=False)
    await show_survey_step(
        bot,
        chat_id,
        state,
        _SPHERE_TEXT,
        reply_markup=sphere_keyboard(),
        bot_question=bot_question,
        replace_step_message=bot_question is not None,
    )


async def _show_sphere_other(
    bot, chat_id: int, state: FSMContext, *, bot_question: Message | None = None
) -> None:
    await state.set_state(SurveyStates.sphere)
    await state.update_data(survey_sphere_custom=True)
    await show_survey_step(
        bot,
        chat_id,
        state,
        _SPHERE_OTHER_TEXT,
        reply_markup=survey_back_keyboard(),
        bot_question=bot_question,
        replace_step_message=bot_question is not None,
    )


async def _show_level(
    bot, chat_id: int, state: FSMContext, *, bot_question: Message | None = None
) -> None:
    await state.set_state(SurveyStates.current_level)
    await show_survey_step(
        bot,
        chat_id,
        state,
        _LEVEL_TEXT,
        reply_markup=level_keyboard(),
        bot_question=bot_question,
        replace_step_message=bot_question is not None,
    )


async def _show_skills(
    bot, chat_id: int, state: FSMContext, *, bot_question: Message | None = None
) -> None:
    await state.set_state(SurveyStates.skills)
    await show_survey_step(
        bot,
        chat_id,
        state,
        _SKILLS_TEXT,
        reply_markup=survey_back_keyboard(),
        bot_question=bot_question,
        replace_step_message=bot_question is not None,
    )


async def _show_format(
    bot, chat_id: int, state: FSMContext, *, bot_question: Message | None = None
) -> None:
    await state.set_state(SurveyStates.preferred_format)
    await show_survey_step(
        bot,
        chat_id,
        state,
        _FORMAT_TEXT,
        reply_markup=format_keyboard(),
        bot_question=bot_question,
        replace_step_message=bot_question is not None,
    )


async def _show_hours(
    bot, chat_id: int, state: FSMContext, *, bot_question: Message | None = None
) -> None:
    await state.set_state(SurveyStates.hours_per_week)
    await state.update_data(survey_hours_custom=False)
    await show_survey_step(
        bot,
        chat_id,
        state,
        _HOURS_TEXT,
        reply_markup=hours_keyboard(),
        bot_question=bot_question,
        replace_step_message=bot_question is not None,
    )


async def _show_hours_custom(
    bot, chat_id: int, state: FSMContext, *, bot_question: Message | None = None
) -> None:
    await state.set_state(SurveyStates.hours_per_week)
    await state.update_data(survey_hours_custom=True)
    await show_survey_step(
        bot,
        chat_id,
        state,
        _HOURS_CUSTOM_TEXT,
        reply_markup=survey_back_keyboard(),
        bot_question=bot_question,
        replace_step_message=bot_question is not None,
    )


async def _show_motivation(
    bot, chat_id: int, state: FSMContext, *, bot_question: Message | None = None
) -> None:
    await state.set_state(SurveyStates.motivation)
    await state.update_data(survey_motivation_custom=False)
    await show_survey_step(
        bot,
        chat_id,
        state,
        _MOTIVATION_TEXT,
        reply_markup=motivation_keyboard(),
        bot_question=bot_question,
        replace_step_message=bot_question is not None,
    )


async def _show_motivation_other(
    bot, chat_id: int, state: FSMContext, *, bot_question: Message | None = None
) -> None:
    await state.set_state(SurveyStates.motivation)
    await state.update_data(survey_motivation_custom=True)
    await show_survey_step(
        bot,
        chat_id,
        state,
        _MOTIVATION_OTHER_TEXT,
        reply_markup=survey_back_keyboard(),
        bot_question=bot_question,
        replace_step_message=bot_question is not None,
    )


async def _show_confirm(
    bot, chat_id: int, state: FSMContext, *, bot_question: Message | None = None
) -> None:
    await state.set_state(SurveyStates.confirm)
    data = await state.get_data()
    await show_survey_step(
        bot,
        chat_id,
        state,
        format_profile_summary(data),
        reply_markup=confirm_profile_keyboard(),
        bot_question=bot_question,
        replace_step_message=bot_question is not None,
    )


async def _save_choice_in_message(callback: CallbackQuery, value: str) -> None:
    if not callback.message:
        return
    text = callback.message.text or callback.message.html_text or ""
    if "Ваш выбор:" in text:
        text = text.split("\n\nВаш выбор:")[0]
    await callback.message.edit_text(
        f"{text}\n\nВаш выбор: <b>{value}</b>",
        parse_mode="HTML",
        reply_markup=None,
    )


async def start_survey(message: Message, state: FSMContext) -> None:
    await state.clear()
    await _show_goal(message.bot, message.chat.id, state, hide_menu=True)


@router.message(Command("survey"))
async def cmd_survey(message: Message, state: FSMContext) -> None:
    await start_survey(message, state)


@router.callback_query(F.data == "profile:restart")
async def restart_survey(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.answer()
    if not callback.message:
        return
    await state.clear()
    await _show_goal(
        callback.bot,
        callback.message.chat.id,
        state,
        bot_question=callback.message,
        hide_menu=True,
    )


@router.callback_query(F.data == SURVEY_BACK_CALLBACK, StateFilter(SurveyStates))
async def survey_go_back(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.answer()
    if not callback.message:
        return
    bot = callback.bot
    chat_id = callback.message.chat.id
    msg = callback.message
    st = await state.get_state()
    data = await state.get_data()

    if st == SurveyStates.sphere.state:
        if data.get("survey_sphere_custom"):
            await _show_sphere(bot, chat_id, state, bot_question=msg)
        else:
            await _show_goal(bot, chat_id, state, bot_question=msg)
    elif st == SurveyStates.current_level.state:
        await _show_sphere(bot, chat_id, state, bot_question=msg)
    elif st == SurveyStates.skills.state:
        await _show_level(bot, chat_id, state, bot_question=msg)
    elif st == SurveyStates.preferred_format.state:
        await _show_skills(bot, chat_id, state, bot_question=msg)
    elif st == SurveyStates.hours_per_week.state:
        if data.get("survey_hours_custom"):
            await _show_hours(bot, chat_id, state, bot_question=msg)
        else:
            await _show_format(bot, chat_id, state, bot_question=msg)
    elif st == SurveyStates.motivation.state:
        if data.get("survey_motivation_custom"):
            await _show_motivation(bot, chat_id, state, bot_question=msg)
        else:
            await _show_hours(bot, chat_id, state, bot_question=msg)
    elif st == SurveyStates.confirm.state:
        await _show_motivation(bot, chat_id, state, bot_question=msg)
    else:
        await callback.answer("Назад недоступно", show_alert=True)


@router.callback_query(F.data == "generate:cancel")
async def cancel_generation(callback: CallbackQuery, state: FSMContext) -> None:
    gen_cancel(callback.from_user.id)
    await callback.answer("Ожидание отменено")
    await state.clear()
    if callback.message:
        await show_survey_step(
            callback.bot,
            callback.message.chat.id,
            state,
            "Генерация отменена.\n\n/survey — новый опрос",
            bot_question=callback.message,
            reply_markup=main_menu_keyboard(),
        )


@router.message(SurveyStates.goal, F.text)
async def process_goal(message: Message, state: FSMContext) -> None:
    await state.update_data(goal=message.text.strip())
    await _show_sphere(message.bot, message.chat.id, state)


@router.callback_query(SurveyStates.sphere, F.data.startswith("sphere:"))
async def process_sphere_callback(callback: CallbackQuery, state: FSMContext) -> None:
    sphere = callback.data.split(":", 1)[1]
    await callback.answer()
    if sphere == "Другое":
        await _show_sphere_other(
            callback.bot, callback.message.chat.id, state, bot_question=callback.message
        )
        return
    await _save_choice_in_message(callback, sphere)
    await state.update_data(sphere=sphere)
    await _go_to_level(callback, state)


@router.message(SurveyStates.sphere, F.text)
async def process_sphere_text(message: Message, state: FSMContext) -> None:
    await state.update_data(sphere=message.text.strip(), survey_sphere_custom=False)
    await _go_to_level(message, state)


async def _go_to_level(
    source: Message | CallbackQuery,
    state: FSMContext,
) -> None:
    message = source.message if isinstance(source, CallbackQuery) else source
    bot_question = source.message if isinstance(source, CallbackQuery) else None
    await _show_level(message.bot, message.chat.id, state, bot_question=bot_question)


@router.callback_query(SurveyStates.current_level, F.data.startswith("level:"))
async def process_level(callback: CallbackQuery, state: FSMContext) -> None:
    level = callback.data.split(":", 1)[1]
    await callback.answer()
    level_label = {
        "beginner": "Новичок",
        "middle": "Средний",
        "advanced": "Продвинутый",
    }.get(level, level)
    await _save_choice_in_message(callback, level_label)
    await state.update_data(current_level=level)
    await _show_skills(
        callback.bot, callback.message.chat.id, state, bot_question=callback.message
    )


@router.message(SurveyStates.skills, F.text)
async def process_skills(message: Message, state: FSMContext) -> None:
    await state.update_data(skills=message.text.strip())
    await _show_format(message.bot, message.chat.id, state)


@router.callback_query(SurveyStates.preferred_format, F.data.startswith("format:"))
async def process_format(callback: CallbackQuery, state: FSMContext) -> None:
    fmt = callback.data.split(":", 1)[1]
    await callback.answer()
    fmt_label = {
        "video": "Видео",
        "text": "Статьи",
        "mixed": "Статьи + Видео",
    }.get(fmt, fmt)
    await _save_choice_in_message(callback, fmt_label)
    await state.update_data(preferred_format=fmt)
    await _show_hours(
        callback.bot, callback.message.chat.id, state, bot_question=callback.message
    )


@router.callback_query(SurveyStates.hours_per_week, F.data == "hours:custom")
async def process_hours_custom(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.answer()
    await _show_hours_custom(
        callback.bot, callback.message.chat.id, state, bot_question=callback.message
    )


@router.callback_query(SurveyStates.hours_per_week, F.data.startswith("hours:"))
async def process_hours_callback(callback: CallbackQuery, state: FSMContext) -> None:
    if callback.data == "hours:custom":
        return
    hours = int(callback.data.split(":")[1])
    await callback.answer()
    await _save_choice_in_message(callback, f"{hours} ч/нед")
    await state.update_data(hours_per_week=hours)
    await _go_to_motivation(callback, state)


@router.message(SurveyStates.hours_per_week, F.text)
async def process_hours_text(message: Message, state: FSMContext) -> None:
    text = message.text.strip()
    if not text.isdigit() or int(text) < 1:
        await message.answer("Введите целое число больше 0, например 10.")
        return
    await state.update_data(hours_per_week=int(text))
    await _go_to_motivation(message, state)


async def _go_to_motivation(
    source: Message | CallbackQuery,
    state: FSMContext,
) -> None:
    message = source.message if isinstance(source, CallbackQuery) else source
    bot_question = source.message if isinstance(source, CallbackQuery) else None
    await _show_motivation(message.bot, message.chat.id, state, bot_question=bot_question)


@router.callback_query(SurveyStates.motivation, F.data.startswith("motivation:"))
async def process_motivation(callback: CallbackQuery, state: FSMContext) -> None:
    motivation = callback.data.split(":", 1)[1]
    await callback.answer()
    if motivation == "other":
        await _show_motivation_other(
            callback.bot, callback.message.chat.id, state, bot_question=callback.message
        )
        return
    motivation_label = {
        "новая профессия": "Новая профессия",
        "карьерный рост": "Карьерный рост",
        "хобби": "Хобби",
        "учёба": "Учебная цель",
    }.get(motivation, motivation)
    await _save_choice_in_message(callback, motivation_label)
    await state.update_data(motivation=motivation)
    await _show_confirm(
        callback.bot, callback.message.chat.id, state, bot_question=callback.message
    )


@router.message(SurveyStates.motivation, F.text)
async def process_motivation_text(message: Message, state: FSMContext) -> None:
    await state.update_data(motivation=message.text.strip())
    await _show_confirm(message.bot, message.chat.id, state)


@router.callback_query(SurveyStates.confirm, F.data == "profile:send")
async def send_profile(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.answer()
    if not callback.message:
        return

    data = await state.get_data()
    user_id = callback.from_user.id
    chat_id = callback.message.chat.id

    if not all(k in data for k in PROFILE_KEYS):
        await show_survey_step(
            callback.bot,
            chat_id,
            state,
            "Не все поля заполнены. Нажмите «Заново» или /survey",
            bot_question=callback.message,
        )
        return

    profile = UserProfileRequest(user_id=user_id, **{k: data[k] for k in PROFILE_KEYS})

    gen_begin(user_id)
    generating_message = await show_survey_step(
        callback.bot,
        chat_id,
        state,
        "<b>⏳ Генерирую персональный маршрут…</b>\n"
        "<i>Это может занять до минуты.</i>",
        reply_markup=generating_keyboard(),
        bot_question=callback.message,
    )

    try:
        track = await api.create_profile_and_generate_track(profile)
    except UnsupportedSphereError as e:
        if is_cancelled(user_id):
            return
        try:
            await generating_message.delete()
        except Exception:
            await clear_survey_message(callback.bot, chat_id, state)
        await state.clear()
        await show_survey_step(
            callback.bot,
            chat_id,
            state,
            format_unsupported_sphere(
                str(e),
                e.fallback_materials,
                feedback_saved=e.feedback_saved,
            ),
            reply_markup=unsupported_sphere_keyboard(),
            restore_menu=True,
        )
        return
    except ApiError as e:
        logger.warning("API error for user %s: %s", user_id, e)
        if is_cancelled(user_id):
            return
        try:
            await generating_message.delete()
        except Exception:
            await clear_survey_message(callback.bot, chat_id, state)
        await show_survey_step(
            callback.bot,
            chat_id,
            state,
            "<b>❌ Не удалось получить маршрут с сервера</b>\n\n"
            "Проверьте, что бэкенд запущен, и повторите запрос.",
            reply_markup=api_error_keyboard(),
            restore_menu=True,
        )
        return
    except Exception as e:
        logger.exception("Unexpected error calling API")
        if is_cancelled(user_id):
            return
        try:
            await generating_message.delete()
        except Exception:
            await clear_survey_message(callback.bot, chat_id, state)
        await show_survey_step(
            callback.bot,
            chat_id,
            state,
            f"<b>❌ Ошибка при обращении к API</b>\n\n<code>{e}</code>",
            reply_markup=api_error_keyboard(),
            restore_menu=True,
        )
        return

    if is_cancelled(user_id):
        return

    try:
        await generating_message.delete()
    except Exception:
        await clear_survey_message(callback.bot, chat_id, state)
    await state.clear()
    await send_track_to_user(
        callback.message, user_id, track, restore_menu=True
    )
