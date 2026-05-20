"""Утилиты опроса без резких удалений сообщений."""

from aiogram import Bot
from aiogram.exceptions import TelegramBadRequest
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from bot.keyboards.reply import main_menu_keyboard, remove_menu_keyboard


async def _delete_message(bot: Bot, chat_id: int, message_id: int | None) -> None:
    if not message_id:
        return
    try:
        await bot.delete_message(chat_id, message_id)
    except TelegramBadRequest:
        pass


async def hide_reply_keyboard(bot: Bot, chat_id: int) -> None:
    """Убирает нижние кнопки меню без лишнего текста в чате."""
    msg = await bot.send_message(chat_id, "\u2060", reply_markup=remove_menu_keyboard())
    try:
        await msg.delete()
    except TelegramBadRequest:
        pass


async def restore_reply_keyboard(bot: Bot, chat_id: int) -> None:
    msg = await bot.send_message(
        chat_id,
        "\u2060",
        reply_markup=main_menu_keyboard(),
    )
    try:
        await msg.delete()
    except TelegramBadRequest:
        pass


async def show_survey_step(
    bot: Bot,
    chat_id: int,
    state: FSMContext,
    text: str,
    *,
    reply_markup=None,
    user_answer: Message | None = None,
    bot_question: Message | None = None,
    replace_step_message: bool = False,
    hide_menu: bool = False,
    restore_menu: bool = False,
) -> Message:
    if hide_menu:
        await hide_reply_keyboard(bot, chat_id)
    if replace_step_message and bot_question:
        try:
            await bot_question.delete()
        except TelegramBadRequest:
            pass
    sent = await bot.send_message(
        chat_id,
        text,
        parse_mode="HTML",
        reply_markup=reply_markup,
    )
    await state.update_data(survey_msg_id=sent.message_id)
    if restore_menu:
        await restore_reply_keyboard(bot, chat_id)
    return sent


async def clear_survey_message(bot: Bot, chat_id: int, state: FSMContext) -> None:
    data = await state.get_data()
    await _delete_message(bot, chat_id, data.get("survey_msg_id"))
    await state.update_data(survey_msg_id=None)
