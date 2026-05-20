from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from bot.keyboards.reply import (
    MENU_BUTTON_TEXTS,
    MENU_HELP,
    MENU_SURVEY,
    MENU_TRACK,
    main_menu_keyboard,
)

router = Router()


@router.message(F.text.in_(MENU_BUTTON_TEXTS))
async def handle_menu_button(message: Message, state: FSMContext) -> None:
    text = message.text
    if text == MENU_SURVEY:
        from bot.handlers.survey import start_survey

        await start_survey(message, state)
    elif text == MENU_TRACK:
        from bot.handlers.track import cmd_track

        await cmd_track(message)
    elif text == MENU_HELP:
        await cmd_help(message)


@router.message(Command("start"))
async def cmd_start(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer(
        "<b>👋 Привет! Я Progressors — твой ИИ-навигатор в обучении.</b>\n\n"
        "Помогу собрать персональный маршрут из бесплатных русскоязычных материалов: "
        "курсов, видео, статей и лекций.\n\n"
        "Сначала задам несколько вопросов о целях и уровне, "
        "затем отправлю данные на сервер и покажу пошаговый трек.\n\n"
        "Используйте кнопки внизу или меню (☰) у поля ввода:\n"
        "«Начать опрос», «Сохранённый маршрут», «Справка».\n\n"
        "Команды: /survey, /track, /help",
        parse_mode="HTML",
        reply_markup=main_menu_keyboard(),
    )


@router.message(Command("help"))
async def cmd_help(message: Message) -> None:
    await message.answer(
        "<b>Как пользоваться ботом</b>\n\n"
        "1) Нажмите «Начать опрос» или /survey и пройдите короткий опрос.\n"
        "2) Подтвердите профиль — бот сформирует маршрут.\n"
        "3) В карточке маршрута листайте шаги стрелками ⬅️➡️.\n"
        "4) Оценивайте шаги кнопками, чтобы маршрут адаптировался под вас.\n\n"
        "<b>Быстрые действия</b>\n"
        "«Начать опрос» — новый опрос\n"
        "«Сохранённый маршрут» — последний маршрут\n"
        "«Справка» — эта подсказка",
        parse_mode="HTML",
        reply_markup=main_menu_keyboard(),
    )
